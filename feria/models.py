from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models import Max


class Ubicacion(models.Model):
    nombre = models.CharField(max_length=100)
    direccion = models.CharField(max_length=200)

    def __str__(self):
        return self.nombre


class Vendedor(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='vendedor'
    )
    nombre_comercial = models.CharField(max_length=100)
    telefono = models.CharField(max_length=20, blank=True)

    def __str__(self):
        return self.nombre_comercial


class Puesto(models.Model):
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
    puesto = models.ForeignKey(Puesto, on_delete=models.CASCADE, related_name='productos')
    nombre = models.CharField(max_length=100)
    precio = models.PositiveIntegerField()  # CLP, sin decimales
    stock = models.PositiveIntegerField(default=0)
    activo = models.BooleanField(default=True)
    descripcion = models.TextField(blank=True)
    # Imagen de portada opcional (requiere la librería Pillow)
    portada = models.ImageField(upload_to='portadas', blank=True, null=True)

    def __str__(self):
        return self.nombre


class Resena(models.Model):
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
