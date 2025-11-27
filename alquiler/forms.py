from datetime import date, timedelta
from decimal import Decimal

from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User

from .models import AlquilerReal, Producto, Pago


# =========================
#  REGISTRO / USUARIOS
# =========================

from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User

class CustomUserCreationForm(UserCreationForm):
    email = forms.EmailField(
        required=True,
        widget=forms.EmailInput(attrs={
            "class": "form-control",
            "placeholder": "Escribe tu correo"
        })
    )

    ROL_CHOICES = [
        ("cliente", "Cliente"),
        ("admin", "Administrador"),
    ]

    rol = forms.ChoiceField(
        choices=ROL_CHOICES,
        label="Tipo de usuario",
        widget=forms.Select(attrs={"class": "form-select"})
    )

    class Meta:
        model = User
        fields = ["username", "email", "password1", "password2", "rol"]

# =========================
#  ALQUILERES
# =========================

class AlquilerRealForm(forms.ModelForm):
    FORMAS_PAGO = [
        ("Efectivo", "Efectivo"),
        ("Transferencia", "Transferencia"),
    ]

    producto = forms.ChoiceField(
        label="Producto",
        choices=(),
        widget=forms.Select(attrs={"class": "form-select"})
    )

    cantidad = forms.IntegerField(
        label="Cantidad",
        min_value=1,
        initial=1,
        widget=forms.NumberInput(attrs={"class": "form-control"})
    )

    formapago = forms.ChoiceField(
        choices=FORMAS_PAGO,
        label="Forma de pago",
        widget=forms.Select(attrs={"class": "form-select"})
    )

    class Meta:
        model = AlquilerReal
        fields = [
            "fechainicio",
            "fechafin",
            "direccionlocal",
            "formapago",
            "observaciones",
            "montototal",
        ]
        widgets = {
            "fechainicio": forms.DateInput(attrs={
                "type": "date",
                "class": "form-control"
            }),
            "fechafin": forms.DateInput(attrs={
                "type": "date",
                "class": "form-control"
            }),
            "direccionlocal": forms.TextInput(attrs={"class": "form-control"}),
            "montototal": forms.NumberInput(attrs={
                "class": "form-control",
                "step": "0.01",
                "readonly": "readonly",
            }),
            "observaciones": forms.Textarea(attrs={
                "class": "form-control",
                "rows": 3
            }),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Solo productos activos y con stock
        disponibles = Producto.objects.filter(activo=True, cantidad_dispon__gt=0)
        self.fields["producto"].choices = [
            (p.idproducto, f"{p.nombre} - {p.cantidad_dispon} disp. - {p.precio_uni} C$")
            for p in disponibles
        ]

    def clean(self):
        cleaned_data = super().clean()
        fechainicio = cleaned_data.get("fechainicio")
        fechafin = cleaned_data.get("fechafin")
        producto_id = cleaned_data.get("producto")
        cantidad = cleaned_data.get("cantidad")

        # Validaciones de fecha
        if fechainicio and fechainicio != date.today():
            self.add_error(
                "fechainicio",
                "La fecha de inicio debe ser la fecha de hoy."
            )

        if fechainicio and fechafin:
            if fechafin < fechainicio:
                self.add_error(
                    "fechafin",
                    "La fecha de fin no puede ser anterior a la fecha de inicio."
                )

            if fechafin == fechainicio:
                self.add_error(
                    "fechafin",
                    "Debe alquilar como mínimo 1 día."
                )

            max_fin = fechainicio + timedelta(days=7)
            if fechafin > max_fin:
                self.add_error(
                    "fechafin",
                    "El alquiler no puede ser mayor a 7 días."
                )

        # Validación contra inventario + cálculo de monto
        if producto_id and cantidad:
            try:
                producto_obj = Producto.objects.get(idproducto=int(producto_id))
            except (Producto.DoesNotExist, ValueError):
                self.add_error("producto", "El producto seleccionado no existe.")
            else:
                if cantidad > producto_obj.cantidad_dispon:
                    self.add_error(
                        "cantidad",
                        f"No puedes alquilar {cantidad} unidades; "
                        f"solo hay {producto_obj.cantidad_dispon} disponibles."
                    )
                else:
                    monto = Decimal(cantidad) * producto_obj.precio_uni
                    cleaned_data["montototal"] = monto

        return cleaned_data


# =========================
#  PAGOS
# =========================

class PagoForm(forms.ModelForm):
    class Meta:
        model = Pago
        fields = ["monto", "fecha_pago"]
        widgets = {
            "monto": forms.NumberInput(attrs={
                "class": "form-control",
                "step": "0.01",
                "min": "0"
            }),
            "fecha_pago": forms.DateInput(attrs={
                "class": "form-control",
                "type": "date"
            }),
        }
        labels = {
            "monto": "Monto pagado (C$)",
            "fecha_pago": "Fecha del pago",
        }


# =========================
#  PRODUCTOS (ADMIN)
# =========================

class ProductoForm(forms.ModelForm):
    class Meta:
        model = Producto
        fields = [
     
            "nombre",
            "material",
            "capacidad",
            "dimensiones",
            "cantidad_dispon",
            "precio_uni",
            "descripcion",
            "activo",
        ]
        widgets = {
       
            "nombre": forms.TextInput(attrs={"class": "form-control"}),
            "material": forms.TextInput(attrs={"class": "form-control"}),
            "capacidad": forms.TextInput(attrs={"class": "form-control"}),
            "dimensiones": forms.TextInput(attrs={"class": "form-control"}),
            "cantidad_dispon": forms.NumberInput(attrs={"class": "form-control"}),
            "precio_uni": forms.NumberInput(attrs={"class": "form-control"}),
            "descripcion": forms.Textarea(attrs={"class": "form-control", "rows": 3}),
            "activo": forms.CheckboxInput(attrs={"class": "form-check-input"}),
        }

    