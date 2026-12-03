"""Perfil del usuario: rol y foto."""

from django.conf import settings
from django.db import models

class Perfil(models.Model):

    """Perfil de un usuario: su rol y su foto."""
    ADMIN = "admin"
    GENERAL = "general"
    VENDEDOR = "vendedor"
    ROLES = [
        (ADMIN, "Administrador"),
        (GENERAL, "Usuario General"),
        (VENDEDOR, "Vendedor"),
    ]
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="perfil"
    )
    rol = models.CharField(max_length=10, choices=ROLES, default=GENERAL)
    foto = models.ImageField(upload_to='perfiles', blank=True, null=True)

    def __str__(self):
        return f"{self.user.username} ({self.get_rol_display()})"
    
    class Meta:
        verbose_name = "Perfil"
        verbose_name_plural = "Perfiles"
    
    @property
    def es_admin(self):
        return self.rol == self.ADMIN

    @property
    def es_vendedor(self):
        return self.rol == self.VENDEDOR