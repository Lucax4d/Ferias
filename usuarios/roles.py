"""Función que entrega el rol de un usuario."""

from .models import Perfil


def rol_de(user):
    """Devuelve el rol del usuario; el superusuario cuenta como administrador."""
    if not user.is_authenticated:
        return None
    if user.is_superuser:
        return Perfil.ADMIN
    perfil, _ = Perfil.objects.get_or_create(user=user)
    return perfil.rol