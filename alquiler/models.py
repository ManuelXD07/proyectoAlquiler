from django.db import models

# Tabla Usuarios
class Usuario(models.Model):
    nombre = models.CharField(max_length=100)
    correo = models.EmailField(unique=True)
    telefono = models.CharField(max_length=20, blank=True, null=True)
    direccion = models.CharField(max_length=200, blank=True, null=True)

    def __str__(self):
        return self.nombre

# Tabla Propiedades
class Propiedad(models.Model):
    direccion = models.CharField(max_length=200)
    descripcion = models.TextField(blank=True, null=True)
    precio = models.DecimalField(max_digits=10, decimal_places=2)

    def __str__(self):
        return self.direccion

# Tabla Alquileres
class Alquiler(models.Model):
    usuario = models.ForeignKey(Usuario, on_delete=models.CASCADE)
    propiedad = models.ForeignKey(Propiedad, on_delete=models.CASCADE)
    fecha_inicio = models.DateField()
    fecha_fin = models.DateField()

# Tabla Pagos
class Pago(models.Model):
    alquiler = models.ForeignKey(Alquiler, on_delete=models.CASCADE)
    monto = models.DecimalField(max_digits=10, decimal_places=2)
    fecha_pago = models.DateField()
    


class Producto(models.Model):
    idproducto = models.AutoField(db_column='IDProducto', primary_key=True)
    idcategoria = models.IntegerField(db_column='IDCategoria')
    nombre = models.CharField(db_column='Nombre', max_length=100)
    material = models.CharField(db_column='Material', max_length=100, blank=True, null=True)
    dimensiones = models.CharField(db_column='Dimensiones', max_length=100, blank=True, null=True)
    capacidad = models.CharField(db_column='Capacidad', max_length=50, blank=True, null=True)

    # Estado en la BD es tinyint(1): 0/1 → lo tratamos como booleano
    estado = models.BooleanField(db_column='Estado', default=True)

    cantidad_dispon = models.IntegerField(db_column='CantidadDispon', default=0)
    precio_uni = models.DecimalField(db_column='PrecioUni', max_digits=10, decimal_places=2)
    fecha_registro = models.DateTimeField(db_column='FechaRegistro', blank=True, null=True)
    activo = models.BooleanField(db_column='Activo', default=True)
    observaciones = models.CharField(db_column='Observaciones', max_length=255, blank=True, null=True)
    descripcion = models.CharField(db_column='Descripcion', max_length=255, blank=True, null=True)
    cantidad_minima = models.IntegerField(db_column='CantidadMinima', blank=True, null=True)
    frecuencia_compra = models.CharField(db_column='FrecuenciaCompra', max_length=30, blank=True, null=True)

    class Meta:
        db_table = 'Producto'   # 👈 nombre EXACTO de la tabla en la BD
        managed = False         

    def __str__(self):
        return self.nombre

class AlquilerReal(models.Model):
    idalquiler = models.AutoField(db_column='IDAlquiler', primary_key=True)
    idcliente = models.IntegerField(db_column='IDCliente')
    idempleado = models.IntegerField(db_column='IDEmpleado')
    fechainicio = models.DateField(db_column='FechaInicio')
    fechafin = models.DateField(db_column='FechaFin')
    fechadevolucion = models.DateField(db_column='FechaDevolucion', blank=True, null=True)
    montototal = models.DecimalField(db_column='MontoTotal', max_digits=12, decimal_places=2, blank=True, null=True)
    estado = models.CharField(db_column='Estado', max_length=50, blank=True, null=True)
    direccionlocal = models.CharField(db_column='DireccionLocal', max_length=150, blank=True, null=True)
    observaciones = models.CharField(db_column='Observaciones', max_length=255, blank=True, null=True)
    formapago = models.CharField(db_column='FormaPago', max_length=50, blank=True, null=True)
    fecharegistro = models.DateTimeField(db_column='FechaRegistro', blank=True, null=True)
    ultimaactualizacion = models.DateTimeField(db_column='UltimaActualizacion', blank=True, null=True)

    class Meta:
        db_table = 'Alquiler'  # Nombre EXACTO de la tabla de tu BD
        managed = False        # Django no crea ni modifica esta tabla

    def __str__(self):
        return f"Alquiler #{self.idalquiler}"
    from django.db import models

from django.db import models

# ... aquí van tus otros modelos (Producto, AlquilerReal, etc.) ...


class DetalleAlquiler(models.Model):
    iddetalle = models.AutoField(db_column='IDDetalle', primary_key=True)
    idalquiler = models.IntegerField(db_column='IDAlquiler')
    idproducto = models.IntegerField(db_column='IDProducto')
    cantidad = models.IntegerField(db_column='Cantidad')
    preciounitario = models.DecimalField(db_column='PrecioUnitario', max_digits=10, decimal_places=2)
    subtotal = models.DecimalField(db_column='SubTotal', max_digits=12, decimal_places=2)
    estado = models.CharField(db_column='Estado', max_length=50, blank=True, null=True)
    observaciones = models.CharField(db_column='Observaciones', max_length=255, blank=True, null=True)

    class Meta:
        db_table = 'detalle_alquiler'  # nombre EXACTO de la tabla en MySQL
        managed = False                # la tabla ya existe, Django no la crea ni migra

    def __str__(self):
        return f"Detalle {self.iddetalle} - Alquiler {self.idalquiler}"
    
from django.db import models
from django.utils import timezone

from django.db import models
from django.utils import timezone


class Cliente(models.Model):
    # 🔹 IMPORTANTE: usamos IntegerField, NO AutoField,
    # para poder ponerle el mismo ID que auth_user.id
    idcliente = models.IntegerField(db_column='IDCliente', primary_key=True)

    nombrecompleto = models.CharField(db_column='NombreCompleto', max_length=150)
    telefono = models.CharField(db_column='Telefono', max_length=20, blank=True, null=True)
    direccion = models.CharField(db_column='Direccion', max_length=150, blank=True, null=True)
    correoelectronico = models.CharField(db_column='CorreoElectronico', max_length=150, blank=True, null=True)
    cedula = models.CharField(db_column='Cedula', max_length=30, blank=True, null=True)
    edad = models.IntegerField(db_column='Edad', blank=True, null=True)
    tipocliente = models.CharField(db_column='TipoCliente', max_length=50, blank=True, null=True)
    fecharegistro = models.DateTimeField(db_column='FechaRegistro', default=timezone.now)
    estado = models.BooleanField(db_column='Estado', default=1)
    observaciones = models.CharField(db_column='Observaciones', max_length=255, blank=True, null=True)

    class Meta:
        db_table = 'clientes'
        managed = False  # usamos tabla ya existente

    def __str__(self):
        return self.nombrecompleto

from django.db import models

class AlquilerReal(models.Model):
    idalquiler = models.AutoField(db_column='IDAlquiler', primary_key=True)
    idcliente = models.IntegerField(db_column='IDCliente')
    idempleado = models.IntegerField(db_column='IDEmpleado')
    fechainicio = models.DateField(db_column='FechaInicio')
    fechafin = models.DateField(db_column='FechaFin')
    fechadevolucion = models.DateField(db_column='FechaDevolucion', null=True, blank=True)
    montototal = models.DecimalField(db_column='MontoTotal', max_digits=12, decimal_places=2)
    estado = models.CharField(db_column='Estado', max_length=50)
    direccionlocal = models.CharField(db_column='DireccionLocal', max_length=150)
    observaciones = models.CharField(db_column='Observaciones', max_length=255, null=True, blank=True)
    formapago = models.CharField(db_column='FormaPago', max_length=50)
    fecharegistro = models.DateTimeField(db_column='FechaRegistro')
    ultimaactualizacion = models.DateTimeField(db_column='UltimaActualizacion', null=True, blank=True)

    class Meta:
        db_table = 'alquiler'

    def __str__(self):
        return f"Alquiler #{self.idalquiler}"


class Pago(models.Model):
    id = models.BigAutoField(primary_key=True)
    monto = models.DecimalField(max_digits=10, decimal_places=2)
    fecha_pago = models.DateField()
    alquiler = models.ForeignKey(
        AlquilerReal,
        on_delete=models.CASCADE,
        db_column='alquiler_id',
        related_name='pagos'
    )

    class Meta:
        db_table = 'alquiler_pago'

    def __str__(self):
        return f"Pago #{self.id} - {self.monto} C$"



