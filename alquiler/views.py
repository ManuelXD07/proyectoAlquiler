from decimal import Decimal
import csv
import datetime

from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.auth.models import User
from django.db import transaction
from django.db.models import Sum
from django.http import HttpResponse
from django.shortcuts import render, redirect, get_object_or_404
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt
from decimal import Decimal
from django.contrib.auth.decorators import login_required, user_passes_test
from django.shortcuts import render, redirect
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter

from .forms import (
    CustomUserCreationForm,
    AlquilerRealForm,
    PagoForm,
    ProductoForm,
)

from .models import (
    Usuario,
    Propiedad,
    Alquiler,
    Pago,
    Producto,
    AlquilerReal,
    DetalleAlquiler,
    Cliente,
)



def es_admin(user):
    return user.is_superuser
from .models import (
    Usuario,
    Propiedad,
    Alquiler,      # si ya no lo usas, lo puedes quitar
    Pago,
    Producto,
    AlquilerReal,
    DetalleAlquiler,
    Cliente,
)

# =========================
#  HELPERS
# =========================

def es_admin(user):
    return user.is_superuser


# =========================
#  AUTENTICACIÓN
# =========================
LOCK_DURATIONS = [3*60, 6*60, 9*60, 24*60*60]


@csrf_exempt
def login_view(request):
    """
    Login con:
    - Máx. 3 intentos seguidos.
    - 1er bloqueo: 3 min
    - 2do bloqueo: 6 min
    - 3er bloqueo: 9 min
    - 4to bloqueo: 24 horas
    Los intentos y bloqueos se guardan en la sesión.
    """
    if request.user.is_authenticated:
        return redirect('index')

    error = None
    lockout_remaining = 0  # segundos restantes de bloqueo

    # Leer info de sesión
    fails = request.session.get("login_fails", 0)
    stage = request.session.get("login_lock_stage", 0)  # cuántos bloqueos lleva (0,1,2,3,...)
    lock_until_ts = request.session.get("login_lock_until")  # timestamp en segundos

    now = timezone.now()
    now_ts = now.timestamp()

    # 1) Ver si está bloqueado actualmente
    if lock_until_ts:
        remaining = int(lock_until_ts - now_ts)
        if remaining > 0:
            # Sigue bloqueado
            lockout_remaining = remaining
            # Mensaje en minutos y segundos
            mins = remaining // 60
            secs = remaining % 60
            if mins >= 60:
                horas = mins // 60
                mins = mins % 60
                error = f"Has excedido el número de intentos. El acceso estará bloqueado por aproximadamente {horas}h {mins}min."
            else:
                error = f"Has excedido el número de intentos. Intenta de nuevo en {mins}min {secs}s."
        else:
            # Bloqueo expiró, limpiamos
            lockout_remaining = 0
            request.session["login_lock_until"] = None
            request.session["login_fails"] = 0

    # Si está bloqueado y envía POST, no dejamos ni intentar
    if lockout_remaining > 0 and request.method == "POST":
        return render(request, "alquiler/login.html", {
            "error": error,
            "lockout_remaining": lockout_remaining,
        })

    # 2) Si NO hay bloqueo activo, procesamos el login normal
    if request.method == "POST" and lockout_remaining == 0:
        username = request.POST.get("username")
        password = request.POST.get("password")

        user = authenticate(request, username=username, password=password)

        if user is not None:
            # ✅ Login correcto: reseteamos contador y bloqueos
            request.session["login_fails"] = 0
            request.session["login_lock_stage"] = 0
            request.session["login_lock_until"] = None

            login(request, user)
            return redirect("index")
        else:
            # ❌ Falló el login
            fails += 1

            if fails > 3:
                # Toca bloquear
                # Stage indica cuál bloqueo es: 0 => 1er bloqueo, 1 => 2do, etc.
                if stage >= len(LOCK_DURATIONS):
                    stage = len(LOCK_DURATIONS) - 1  # nos quedamos en el máximo (24h)

                bloqueo_segundos = LOCK_DURATIONS[stage]
                lock_until = now_ts + bloqueo_segundos

                # Guardar en sesión
                request.session["login_lock_until"] = lock_until
                request.session["login_lock_stage"] = stage + 1  # pasamos al siguiente stage para la próxima vez
                request.session["login_fails"] = 0  # reiniciamos fallos

                lockout_remaining = bloqueo_segundos

                mins = bloqueo_segundos // 60
                if bloqueo_segundos >= 24*60*60:
                    error = "Has superado el número de intentos permitidos. Tu cuenta está bloqueada por 24 horas."
                else:
                    error = f"Has superado los 3 intentos. El acceso estará bloqueado por {mins} minutos."
            else:
                # Aún no llega a 3 fallos
                request.session["login_fails"] = fails
                restantes = 3 - fails
                error = f"Usuario o contraseña incorrectos. Intentos restantes antes de bloqueo: {restantes}."

    return render(request, "alquiler/login.html", {
        "error": error,
        "lockout_remaining": lockout_remaining,
    })

def logout_view(request):
    """Cerrar sesión y volver al login."""
    logout(request)
    return redirect("login")


def register_view(request):
    """
    Registro de usuario con correo y rol (cliente / admin).
    Usa CustomUserCreationForm (que tiene username, email, password1, password2, rol).
    """
    if request.method == "POST":
        form = CustomUserCreationForm(request.POST)
        if form.is_valid():
            user = form.save(commit=False)

            # Guardar email desde el form
            email = form.cleaned_data.get("email")
            if email:
                user.email = email

            # Leer el rol desde el form
            rol = form.cleaned_data.get("rol")

            if rol == "admin":
                user.is_superuser = True
                user.is_staff = True
            else:
                user.is_superuser = False
                user.is_staff = False

            user.save()
            return redirect("login")
    else:
        form = CustomUserCreationForm()

    return render(request, "alquiler/register.html", {"form": form})

# =========================
#  VISTAS PRINCIPALES
# =========================

@login_required
def index(request):
    # Términos aceptados en sesión
    terminos_aceptados = request.session.get("terminos_aceptados", False)

    mora = False
    tiene_alquileres = False

    if not request.user.is_superuser:
        tiene_alquileres = AlquilerReal.objects.filter(
            idcliente=request.user.id
        ).exists()

        mora = AlquilerReal.objects.filter(
            idcliente=request.user.id,
            estado__iexact="Mora"
        ).exists()

    # ---------- RESUMEN DE PRODUCTOS (SIN NEGATIVOS) ----------
    productos = Producto.objects.filter(activo=True)

    # normalizamos para que nunca haya cantidades negativas
    productos_normalizados = []
    for p in productos:
        disp = p.cantidad_dispon or 0
        if disp < 0:
            disp = 0
        productos_normalizados.append((p, disp))

    total_disponible = sum(d for _, d in productos_normalizados) or 1

    productos_resumen = []
    for p, disp in productos_normalizados[:5]:
        porcentaje = int((disp / total_disponible) * 100)
        if porcentaje < 0:
            porcentaje = 0
        productos_resumen.append({
            "nombre": p.nombre,
            "disponible": disp,
            "porcentaje": porcentaje,
        })

    contexto = {
        "terminos_aceptados": terminos_aceptados,
        "mora": mora,
        "tiene_alquileres": tiene_alquileres,
        "productos_resumen": productos_resumen,
    }

    return render(request, "alquiler/index.html", contexto)


@login_required
def catalogo(request):
    """Catálogo de productos disponibles."""
    productos = Producto.objects.filter(activo=True, cantidad_dispon__gt=0)
    return render(request, "alquiler/catalogo.html", {"productos": productos})

def es_admin(user):
    return user.is_superuser

from decimal import Decimal
# ...

@login_required
@user_passes_test(es_admin)
def producto_nuevo(request):
    if request.method == "POST":
        form = ProductoForm(request.POST)
        if form.is_valid():
            producto = form.save(commit=False)

            # 🔹 Asignar SIEMPRE una categoría por defecto usando el ID crudo
            #    Asegúrate de que en la tabla de categorías exista el ID 1
            producto.idcategoria_id = 1  # <-- cambia 1 por el IDCategoria que quieras usar por defecto

            # 🔹 Nunca permitir valores negativos
            if producto.cantidad_dispon is None or producto.cantidad_dispon < 0:
                producto.cantidad_dispon = 0
            if producto.precio_uni is None or producto.precio_uni < 0:
                producto.precio_uni = Decimal("0.00")

            producto.save()
            return redirect("catalogo")
    else:
        form = ProductoForm()

    return render(request, "alquiler/producto_form.html", {
        "form": form,
        "modo": "nuevo",
        "error": None,
    })

@login_required
@user_passes_test(es_admin)
def producto_editar(request, idproducto):
    producto = get_object_or_404(Producto, idproducto=idproducto)

    if request.method == "POST":
        form = ProductoForm(request.POST, instance=producto)
        if form.is_valid():
            form.save()
            return redirect("catalogo")
    else:
        form = ProductoForm(instance=producto)

    return render(request, "alquiler/producto_form.html", {
        "form": form,
        "modo": "editar",
        "error": None,
    })

@login_required
@user_passes_test(es_admin)
def producto_eliminar(request, idproducto):
    producto = get_object_or_404(Producto, idproducto=idproducto)

    if request.method == "POST":
        producto.delete()
        return redirect("catalogo")

    return render(request, "alquiler/producto_confirmar_eliminar.html", {
        "producto": producto
    })


# =========================
#  USUARIOS (SOLO ADMIN)
# =========================

@login_required
@user_passes_test(lambda u: u.is_superuser)
def usuarios(request):
    # Clientes = usuarios que NO son superuser
    clientes = User.objects.filter(is_superuser=False).order_by("username")
    # Admins = superusers
    admins = User.objects.filter(is_superuser=True).order_by("username")

    return render(request, "alquiler/usuarios.html", {
        "clientes": clientes,
        "admins": admins,
    })


# =========================
#  ALQUILERES
# =========================

@login_required
def alquiler_nuevo(request):
    if request.method == "POST":
        form = AlquilerRealForm(request.POST)
        if form.is_valid():
            producto_id = int(form.cleaned_data["producto"])
            cantidad = form.cleaned_data["cantidad"]

            with transaction.atomic():
                # Cliente ligado al auth_user.id
                cliente, created = Cliente.objects.get_or_create(
                    idcliente=request.user.id,
                    defaults={
                        "nombrecompleto": request.user.get_full_name() or request.user.username,
                        "correoelectronico": request.user.email or "",
                        "fecharegistro": timezone.now(),
                        "estado": 1,
                    }
                )

                producto = Producto.objects.select_for_update().get(idproducto=producto_id)

                if cantidad > producto.cantidad_dispon:
                    form.add_error(
                        "cantidad",
                        f"Solo hay {producto.cantidad_dispon} unidades disponibles."
                    )
                else:
                    alquiler = form.save(commit=False)

                    # Ligamos el alquiler al auth_user.id
                    alquiler.idcliente = cliente.idcliente  # = request.user.id
                    alquiler.idempleado = 1  # o el empleado que corresponda
                    alquiler.estado = "Pendiente"

                    monto = form.cleaned_data.get("montototal") or 0
                    alquiler.montototal = monto

                    alquiler.save()

                    # DetalleAlquiler
                    subtotal = monto
                    DetalleAlquiler.objects.create(
                        idalquiler=alquiler.idalquiler,
                        idproducto=producto.idproducto,
                        cantidad=cantidad,
                        preciounitario=producto.precio_uni,
                        subtotal=subtotal,
                        estado="Pendiente",
                        observaciones=alquiler.observaciones or ""
                    )

                    # Actualizar inventario
                    producto.cantidad_dispon -= cantidad
                    if producto.cantidad_dispon <= 0:
                        producto.cantidad_dispon = 0
                        producto.estado = 0
                    producto.save()

                    return redirect("index")
    else:
        form = AlquilerRealForm()

    productos = Producto.objects.filter(activo=True, cantidad_dispon__gt=0)

    return render(
        request,
        "alquiler/alquiler_nuevo.html",
        {"form": form, "productos": productos},
    )


@login_required
def alquiler_lista(request):
    """
    Lista de alquileres:
    - Si es admin (superuser): ve todos los alquileres.
    - Si es usuario normal: solo sus alquileres (IDCliente = auth_user.id).
    """
    if request.user.is_superuser:
        # Admin ve todos
        alquileres = (
            AlquilerReal.objects
            .order_by("-fechainicio")
        )
    else:
        # Usuario normal ve solo los suyos
        alquileres = (
            AlquilerReal.objects
            .filter(idcliente=request.user.id)  # usamos auth_user.id
            .order_by("-fechainicio")
        )

    return render(request, "alquiler/alquiler_lista.html", {
        "alquileres": alquileres
    })


# =========================
#  PAGOS
# =========================

from django.utils import timezone

@login_required
def pagos_lista(request):
    user = request.user
    hoy = timezone.now().date()

    if user.is_superuser:
        # Admin ve TODOS los pagos y TODOS los alquileres pendientes
        pagos = (
            Pago.objects
            .select_related("alquiler")
            .order_by("-fecha_pago")
        )

        alquileres_pendientes = (
            AlquilerReal.objects
            .filter(estado__iexact="Pendiente")
            .order_by("-fechainicio")
        )

        # Para el admin estas dos variables no las usamos realmente
        mora = False
        tiene_alquileres = False

    else:
        # Cliente: solo sus pagos
        pagos = (
            Pago.objects
            .filter(alquiler__idcliente=user.id)
            .select_related("alquiler")
            .order_by("-fecha_pago")
        )

        # Cliente: solo SUS alquileres pendientes
        alquileres_pendientes = (
            AlquilerReal.objects
            .filter(idcliente=user.id, estado__iexact="Pendiente")
            .order_by("-fechainicio")
        )

        # 👉 Para reutilizar el card de devoluciones:
        tiene_alquileres = AlquilerReal.objects.filter(
            idcliente=user.id
        ).exists()

        mora = AlquilerReal.objects.filter(
            idcliente=user.id,
            estado__in=["Pendiente", "Devolución solicitada"],
            fechafin__lt=hoy
        ).exists()

    return render(
        request,
        "alquiler/pagos_lista.html",
        {
            "pagos": pagos,
            "alquileres_pendientes": alquileres_pendientes,
            "mora": mora,
            "tiene_alquileres": tiene_alquileres,
        }
    )
def _filtrar_qs_reporte(tipo, fecha_desde, fecha_hasta):
    """
    Devuelve (tipo_normalizado, queryset_filtrado, campo_fecha)
    tipo: 'alquileres' | 'pagos' | 'productos'
    """
    # Normalizar tipo
    if tipo not in ("alquileres", "pagos", "productos"):
        tipo = "alquileres"

    if tipo == "pagos":
        qs = Pago.objects.select_related("alquiler").all()
        campo_fecha = "fecha_pago"
    elif tipo == "productos":
        qs = Producto.objects.all()
        campo_fecha = None  # productos no tienen fecha base
    else:
        qs = AlquilerReal.objects.all()
        campo_fecha = "fechainicio"

    # Parsear fechas
    fd = fh = None
    try:
        if fecha_desde:
            fd = datetime.datetime.strptime(fecha_desde, "%Y-%m-%d").date()
    except ValueError:
        fd = None

    try:
        if fecha_hasta:
            fh = datetime.datetime.strptime(fecha_hasta, "%Y-%m-%d").date()
    except ValueError:
        fh = None

    # Aplicar filtros por fecha si aplica
    if campo_fecha and fd:
        qs = qs.filter(**{f"{campo_fecha}__gte": fd})
    if campo_fecha and fh:
        qs = qs.filter(**{f"{campo_fecha}__lte": fh})

    return tipo, qs, campo_fecha
@login_required
@user_passes_test(lambda u: u.is_superuser)
def reportes(request):
    """
    Vista de reportes con 'tablas dinámicas'.
    Más adelante puedes ir cambiando los filtros / agrupaciones.
    """
    tipo = request.GET.get("tipo", "alquileres")  # alquileres / pagos / productos

    context = {"tipo": tipo}

    if tipo == "pagos":
        context["pagos"] = Pago.objects.select_related("alquiler").order_by("-fecha_pago")
    elif tipo == "productos":
        context["productos"] = Producto.objects.all().order_by("nombre")
    else:
        # por defecto: alquileres
        context["alquileres"] = AlquilerReal.objects.order_by("-fechainicio")

    return render(request, "alquiler/reportes.html", context)
@login_required
@user_passes_test(lambda u: u.is_superuser)
def exportar_reporte_excel(request):
    tipo = request.GET.get("tipo", "alquileres")
    fecha_desde = request.GET.get("fecha_desde", "")
    fecha_hasta = request.GET.get("fecha_hasta", "")

    tipo, qs, campo_fecha = _filtrar_qs_reporte(tipo, fecha_desde, fecha_hasta)

    # Configuración de respuesta
    filename = f"reporte_{tipo}.csv"
    response = HttpResponse(content_type="text/csv")
    response["Content-Disposition"] = f'attachment; filename="{filename}"'

    writer = csv.writer(response)

    if tipo == "alquileres":
        writer.writerow(["ID alquiler", "ID cliente", "Fecha inicio", "Fecha fin", "Monto total", "Estado"])
        for a in qs.order_by("-fechainicio"):
            writer.writerow([a.idalquiler, a.idcliente, a.fechainicio, a.fechafin, a.montototal, a.estado])

    elif tipo == "pagos":
        writer.writerow(["ID pago", "ID alquiler", "ID cliente", "Monto", "Fecha pago"])
        for p in qs.order_by("-fecha_pago"):
            writer.writerow([
                p.id,
                p.alquiler.idalquiler,
                p.alquiler.idcliente,
                p.monto,
                p.fecha_pago,
            ])

    else:  # productos
        writer.writerow(["Producto", "Material", "Capacidad", "Stock disponible", "Precio unitario"])
        for prod in qs.order_by("nombre"):
            writer.writerow([
                prod.nombre,
                prod.material,
                prod.capacidad,
                prod.cantidad_dispon,
                prod.precio_uni,
            ])

    return response
@login_required
@user_passes_test(lambda u: u.is_superuser)
def exportar_reporte_pdf(request):
    tipo = request.GET.get("tipo", "alquileres")
    fecha_desde = request.GET.get("fecha_desde", "")
    fecha_hasta = request.GET.get("fecha_hasta", "")

    tipo, qs, campo_fecha = _filtrar_qs_reporte(tipo, fecha_desde, fecha_hasta)

    response = HttpResponse(content_type="application/pdf")
    response["Content-Disposition"] = f'attachment; filename="reporte_{tipo}.pdf"'

    p = canvas.Canvas(response, pagesize=letter)
    width, height = letter

    y = height - 50
    p.setFont("Helvetica-Bold", 14)
    p.drawString(50, y, f"Reporte de {tipo.capitalize()}")
    y -= 20

    p.setFont("Helvetica", 10)
    if fecha_desde or fecha_hasta:
        p.drawString(50, y, f"Rango de fechas: {fecha_desde or 'N/A'} - {fecha_hasta or 'N/A'}")
        y -= 20

    p.setFont("Helvetica", 9)

    if tipo == "alquileres":
        p.drawString(50, y, "ID  Cliente  F.Inicio   F.Fin      Monto   Estado")
        y -= 15
        for a in qs.order_by("-fechainicio"):
            if y < 50:
                p.showPage()
                y = height - 50
            linea = f"{a.idalquiler}   {a.idcliente}   {a.fechainicio}   {a.fechafin}   {a.montototal}   {a.estado}"
            p.drawString(50, y, linea)
            y -= 12

    elif tipo == "pagos":
        p.drawString(50, y, "IDPago  IDAlq  Cliente  Monto    Fecha")
        y -= 15
        for pag in qs.order_by("-fecha_pago"):
            if y < 50:
                p.showPage()
                y = height - 50
            linea = f"{pag.id}   {pag.alquiler.idalquiler}   {pag.alquiler.idcliente}   {pag.monto}   {pag.fecha_pago}"
            p.drawString(50, y, linea)
            y -= 12

    else:  # productos
        p.drawString(50, y, "Producto   Stock   Precio")
        y -= 15
        for prod in qs.order_by("nombre"):
            if y < 50:
                p.showPage()
                y = height - 50
            linea = f"{prod.nombre}   {prod.cantidad_dispon}   {prod.precio_uni}"
            p.drawString(50, y, linea)
            y -= 12

    p.showPage()
    p.save()
    return response


@login_required
def pago_nuevo(request, idalquiler):
    """
    Registrar un pago para un alquiler específico.
    - El cliente solo puede pagar SUS alquileres.
    - El admin puede pagar cualquiera.
    - El monto debe ser EXACTAMENTE igual al saldo pendiente.
    """
    try:
        alquiler = AlquilerReal.objects.get(idalquiler=idalquiler)
    except AlquilerReal.DoesNotExist:
        return redirect("pagos_lista")

    # Seguridad: cliente solo ve/paga sus alquileres
    if not request.user.is_superuser and alquiler.idcliente != request.user.id:
        return redirect("pagos_lista")

    # Total pagado hasta ahora (usando aggregate)
    pagos_previos = Pago.objects.filter(alquiler=alquiler)
    total_pagado = pagos_previos.aggregate(total=Sum("monto"))["total"] or 0

    # Saldo pendiente
    saldo_pendiente = alquiler.montototal - total_pagado

    # Si ya está totalmente pagado
    if saldo_pendiente <= 0:
        alquiler.estado = "Pagado"
        alquiler.save()
        return redirect("pagos_lista")

    error = None

    if request.method == "POST":
        monto_str = request.POST.get("monto", "").strip()

        if not monto_str:
            error = "Debes ingresar un monto."
        else:
            try:
                monto = float(monto_str)
            except ValueError:
                error = "El monto ingresado no es válido."
            else:
                saldo_float = float(saldo_pendiente)

                if monto <= 0:
                    error = "El monto debe ser mayor a cero."
                elif abs(monto - saldo_float) > 0.01:
                    error = f"Debes pagar exactamente el saldo pendiente: {saldo_pendiente} C$."
                else:
                    # Monto correcto: crear pago
                    Pago.objects.create(
                        monto=monto,  # Django lo convertirá al tipo del campo (DecimalField)
                        fecha_pago=timezone.now().date(),
                        alquiler=alquiler,
                    )

                    # Marcar alquiler como pagado
                    alquiler.estado = "Pagado"
                    alquiler.save()

                    return redirect("pagos_lista")

        # Si hubo error, volvemos a pintar el formulario con el mensaje
        return render(
            request,
            "alquiler/pago_nuevo.html",
            {
                "alquiler": alquiler,
                "error": error,
                "monto": monto_str,
                "total_pagado": total_pagado,
                "saldo_pendiente": saldo_pendiente,
            }
        )

    # GET: mostrar formulario con el saldo pendiente ya precargado
    return render(
        request,
        "alquiler/pago_nuevo.html",
        {
            "alquiler": alquiler,
            "monto": saldo_pendiente,
            "total_pagado": total_pagado,
            "saldo_pendiente": saldo_pendiente,
        }
    )


# =========================
#  DEVOLUCIONES
# =========================

@login_required
def devoluciones_solicitar(request):
    # 1. Verificar si el usuario tiene mora (fechafin pasada y estado pendiente / devolución solicitada)
    hoy = timezone.now().date()
    tiene_mora = AlquilerReal.objects.filter(
        idcliente=request.user.id,
        estado__in=["Pendiente", "Devolución solicitada"],
        fechafin__lt=hoy
    ).exists()

    if tiene_mora:
        messages.error(
            request,
            "No puedes solicitar devoluciones porque tienes alquileres en mora. "
            "Por favor, ponte al día con tus pagos."
        )
        return redirect("index")

    # 2. Si NO tiene mora, entonces sí puede ver sus alquileres pendientes para devolver
    alquileres = AlquilerReal.objects.filter(
        idcliente=request.user.id,
        estado="Pendiente"
    )

    if request.method == "POST":
        id_alquiler = request.POST.get("alquiler_id")
        motivo = request.POST.get("motivo")
        motivo_personalizado = request.POST.get("motivo_personalizado")

        if not id_alquiler:
            return render(request, "alquiler/devoluciones_solicitar.html", {
                "alquileres": alquileres,
                "error": "Debes seleccionar un alquiler."
            })

        if motivo == "otro":
            motivo_final = motivo_personalizado
        else:
            motivo_final = motivo

        alquiler = AlquilerReal.objects.get(idalquiler=id_alquiler)
        alquiler.estado = "Devolución solicitada"
        alquiler.observaciones = f"Motivo de devolución: {motivo_final}"
        alquiler.save()

        return redirect("alquiler_lista")

    return render(request, "alquiler/devoluciones_solicitar.html", {
        "alquileres": alquileres
    })

@login_required
@user_passes_test(lambda u: u.is_superuser)
def devoluciones_admin(request):
    """
    Vista solo para ADMIN:
    Lista de alquileres con estado 'Devolución solicitada'
    """
    alquileres = (
        AlquilerReal.objects
        .filter(estado="Devolución solicitada")
        .order_by("-fechainicio")
    )

    total = alquileres.count()

    return render(request, "alquiler/devoluciones_admin.html", {
        "alquileres": alquileres,
        "total": total,
    })


# =========================
#  TÉRMINOS Y CONDICIONES
# =========================

@login_required
def aceptar_terminos(request):
    """
    Marca en la sesión que el usuario aceptó los términos.
    Solo se permite por POST.
    """
    if request.method == "POST":
        request.session["terminos_aceptados"] = True
    return redirect("index")
@login_required
@user_passes_test(lambda u: u.is_superuser)
def moras_admin(request):
    """
    Vista SOLO ADMIN:
    - Muestra alquileres vencidos (fechafin < hoy)
    - Que NO están en estado 'Pagado'
    - Calcula días de mora para cada uno
    """
    hoy = timezone.now().date()

    # 1) Traemos alquileres vencidos y NO pagados
    qs = (
        AlquilerReal.objects
        .filter(fechafin__lt=hoy)          # fecha fin pasada
        .exclude(estado__iexact="Pagado")  # cualquiera que no esté marcado como Pagado
        .order_by("fechafin")
    )

    # 2) Convertimos a lista para poder añadirles un atributo calculado
    alquileres_mora = list(qs)

    for a in alquileres_mora:
        # fechainicio/fechafin pueden ser date o datetime según tu modelo
        if hasattr(a.fechafin, "date"):
            fecha_fin = a.fechafin.date()
        else:
            fecha_fin = a.fechafin

        a.dias_mora = (hoy - fecha_fin).days  # número de días de retraso

    total = len(alquileres_mora)

    return render(request, "alquiler/moras_admin.html", {
        "alquileres_mora": alquileres_mora,
        "total": total,
        "hoy": hoy,
    })