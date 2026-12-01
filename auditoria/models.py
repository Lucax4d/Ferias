"""Registro de auditoría de movimientos del sistema."""

from django.conf import settings
from django.db import models


class RegistroAuditoria(models.Model):
    class Meta:
        verbose_name = "Registro de auditoría"
        verbose_name_plural = "Registros de auditoría"

    """Guarda cada movimiento relevante realizado en la plataforma."""

    CREAR = 'crear'
    EDITAR = 'editar'
    ELIMINAR = 'eliminar'
    ROL = 'rol'
    ORDEN = 'orden'
    ACCIONES = [
        (CREAR, 'Creación'),
        (EDITAR, 'Edición'),
        (ELIMINAR, 'Eliminación'),
        (ROL, 'Cambio de rol'),
        (ORDEN, 'Orden / Pago'),
    ]

    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='registros_auditoria',
    )
    accion = models.CharField(max_length=12, choices=ACCIONES, default=EDITAR)
    modulo = models.CharField(max_length=50)
    objeto_id = models.CharField(max_length=50, blank=True)
    detalle = models.TextField()
    ip = models.GenericIPAddressField(null=True, blank=True)
    creado = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-creado']

    def __str__(self):
        actor = self.usuario.username if self.usuario else 'Sistema'
        return f'[{self.creado:%d/%m/%Y %H:%M}] {actor}: {self.get_accion_display()} en {self.modulo}'
