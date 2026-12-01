"""Modelos de eventos y de asistencia de los usuarios."""

from django.conf import settings
from django.db import models

from feria.models import Ubicacion


class Evento(models.Model):
    class Meta:
        verbose_name = "Evento"
        verbose_name_plural = "Eventos"

    """Evento de la feria con tipo, fecha, ubicación e imagen."""
    FERIA = 'feria'
    BODEGA = 'bodega'
    TIPOS = [
        (FERIA, 'Feria'),
        (BODEGA, 'Venta de bodega'),
        ('liquidacion', 'Liquidación'),
        ('gastronomia', 'Gastronomía'),
        ('familiar', 'Evento familiar'),
        ('cultural', 'Cultural y artesanía'),
    ]

    nombre = models.CharField(max_length=100)
    tipo = models.CharField(max_length=12, choices=TIPOS, default=FERIA)
    descripcion = models.TextField(blank=True)
    fecha = models.DateTimeField()
    ubicacion = models.ForeignKey(Ubicacion, on_delete=models.PROTECT, related_name='eventos')
    # Foto opcional que se muestra en el carrusel del inicio
    imagen = models.ImageField(upload_to="portadas/eventos/", blank=True, null=True)

    def __str__(self):
        return self.nombre


class Asistencia(models.Model):
    class Meta:
        verbose_name = "Asistencia"
        verbose_name_plural = "Asistencias"

    """Inscripción de un usuario a un evento; no se puede repetir."""
    evento = models.ForeignKey(Evento, on_delete=models.CASCADE, related_name='asistencias')
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    creada = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['evento', 'user'], name='una_asistencia_por_usuario')
        ]

    def __str__(self):
        return f'{self.user.username} -> {self.evento.nombre}'
