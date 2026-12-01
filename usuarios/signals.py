"""Señal que crea el Perfil cuando se crea un usuario."""

from django.conf import settings
from django.db.models.signals import post_save
from django.dispatch import receiver

from .models import Perfil


@receiver(post_save, sender=settings.AUTH_USER_MODEL)
def crear_perfil(sender, instance, created, **kwargs):
    """Crea el Perfil al crear un usuario: administrador si es superusuario, general si no."""
    if created:
        rol = Perfil.ADMIN if instance.is_superuser else Perfil.GENERAL
        Perfil.objects.create(user=instance, rol=rol)