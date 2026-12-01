"""Modelos del negocio: ubicaciones, vendedores, puestos, productos y reseñas."""

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models import Max


class Ubicacion(models.Model):
    class Meta:
        verbose_name = "Ubicación"
        verbose_name_plural = "Ubicaciones"

    """Lugar físico donde se realiza una feria."""
    nombre = models.CharField(max_length=100)
    direccion = models.CharField(max_length=200)
    imagen = models.ImageField(upload_to='ubicaciones', blank=True, null=True)

    def __str__(self):
        return self.nombre


class Vendedor(models.Model):
    class Meta:
        verbose_name = "Vendedor"
        verbose_name_plural = "Vendedores"

    """Datos comerciales de un usuario que vende en la feria."""
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='vendedor'
    )
    nombre_comercial = models.CharField(max_length=100)
    telefono = models.CharField(max_length=20, blank=True)
    logo = models.ImageField(upload_to='vendedores', blank=True, null=True)

    def __str__(self):
        return self.nombre_comercial


class Puesto(models.Model):
    class Meta:
        verbose_name = "Puesto"
        verbose_name_plural = "Puestos"

    """Puesto de un vendedor en una ubicación; el número se asigna solo."""
    vendedor = models.ForeignKey(Vendedor, on_delete=models.CASCADE, related_name='puestos')
    ubicacion = models.ForeignKey(Ubicacion, on_delete=models.PROTECT, related_name='puestos')
    nombre = models.CharField(max_length=100)
    # El número lo asigna el sistema según el orden de creación dentro de cada ubicación
    numero = models.PositiveIntegerField(editable=False)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['ubicacion', 'numero'], name='puesto_unico_por_ubicacion')
        ]

    def save(self, *args, **kwargs):
        # Si el puesto cambia de ubicación, recibe un número nuevo en la ubicación de destino
        if self.pk:
            anterior = Puesto.objects.filter(pk=self.pk).values_list('ubicacion_id', flat=True).first()
            if anterior != self.ubicacion_id:
                self.numero = None
        if self.numero is None:
            ultimo = Puesto.objects.filter(ubicacion_id=self.ubicacion_id).aggregate(
                ultimo=Max('numero')
            )['ultimo'] or 0
            self.numero = ultimo + 1
        super().save(*args, **kwargs)

    def __str__(self):
        return f'{self.nombre} (N° {self.numero})'


class Producto(models.Model):
    class Meta:
        verbose_name = "Producto"
        verbose_name_plural = "Productos"

    """Producto a la venta: categoría, unidad, precio, oferta, stock e imagen."""
    UNIDAD = 'un'
    KILO = 'kg'
    UNIDADES = [(UNIDAD, 'Por unidad'), (KILO, 'Por kilo')]
    CATEGORIAS = [
        ('fruta', 'Frutas'),
        ('verdura', 'Verduras'),
        ('ropa', 'Ropa'),
        ('articulos', 'Artículos y accesorios'),
        ('hogar', 'Hogar y bazar'),
        ('artesania', 'Artesanía'),
        ('otros', 'Otros'),
    ]

    puesto = models.ForeignKey(Puesto, on_delete=models.CASCADE, related_name='productos')
    nombre = models.CharField(max_length=100)
    categoria = models.CharField(max_length=12, choices=CATEGORIAS, default='otros')
    unidad = models.CharField(max_length=2, choices=UNIDADES, default=UNIDAD)
    precio = models.PositiveIntegerField()  # CLP, sin decimales; si es por kilo, es el precio del kilo
    precio_oferta = models.PositiveIntegerField(null=True, blank=True)
    stock = models.PositiveIntegerField(default=0)
    activo = models.BooleanField(default=True)
    descripcion = models.TextField(blank=True)
    # Imagen de portada opcional (requiere la librería Pillow)
    portada = models.ImageField(upload_to="portadas/productos/", blank=True, null=True)

    @property
    def en_oferta(self):
        return self.precio_oferta is not None and self.precio_oferta < self.precio

    @property
    def precio_final(self):
        return self.precio_oferta if self.en_oferta else self.precio

    @property
    def descuento(self):
        if not self.en_oferta:
            return 0
        return round(100 - self.precio_oferta * 100 / self.precio)

    def clean(self):
        if self.precio is not None and self.precio_oferta is not None and self.precio_oferta >= self.precio:
            raise ValidationError({'precio_oferta': 'La oferta debe ser menor que el precio normal.'})

    def __str__(self):
        return self.nombre


class Resena(models.Model):
    class Meta:
        verbose_name = "Reseña"
        verbose_name_plural = "Reseñas"

    """Reseña de un comprador a un vendedor; una por comprador."""
    CALIFICACIONES = [
        (5, '5 - Excelente'),
        (4, '4 - Muy bueno'),
        (3, '3 - Bueno'),
        (2, '2 - Regular'),
        (1, '1 - Malo'),
    ]
    vendedor = models.ForeignKey(Vendedor, on_delete=models.CASCADE, related_name='resenas')
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='resenas'
    )
    calificacion = models.PositiveSmallIntegerField(
        choices=CALIFICACIONES,
        validators=[MinValueValidator(1), MaxValueValidator(5)],
    )
    comentario = models.TextField(blank=True)
    creada = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-creada']
        constraints = [
            models.UniqueConstraint(fields=['vendedor', 'user'], name='una_resena_por_comprador')
        ]

    def __str__(self):
        return f'{self.user.username} a {self.vendedor.nombre_comercial} ({self.calificacion}/5)'
