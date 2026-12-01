"""Utilidad para registrar movimientos en auditoría."""

from .models import RegistroAuditoria


def _obtener_ip(request):
    if not request:
        return None
    forwarded = request.META.get('HTTP_X_FORWARDED_FOR')
    if forwarded:
        return forwarded.split(',')[0].strip()
    return request.META.get('REMOTE_ADDR')


def registrar_auditoria(request, accion, modulo, detalle, objeto_id=''):
    """Crea un registro de auditoría sin interrumpir el flujo principal."""
    usuario = None
    if request and getattr(request, 'user', None) and request.user.is_authenticated:
        usuario = request.user
    return RegistroAuditoria.objects.create(
        usuario=usuario,
        accion=accion,
        modulo=modulo,
        objeto_id=str(objeto_id) if objeto_id is not None else '',
        detalle=detalle,
        ip=_obtener_ip(request),
    )
