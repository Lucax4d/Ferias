"""Vista exclusiva para administradores del registro de auditoría."""

from django.contrib import messages
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST

from usuarios.decorators import solo_admin

from .models import RegistroAuditoria


@solo_admin
def lista_auditoria(request):
    """Muestra todos los movimientos registrados con filtros simples por acción y módulo."""
    registros = RegistroAuditoria.objects.select_related('usuario').all()
    accion = request.GET.get('accion', '').strip()
    modulo = request.GET.get('modulo', '').strip()
    q = request.GET.get('q', '').strip()

    if accion in dict(RegistroAuditoria.ACCIONES):
        registros = registros.filter(accion=accion)
    else:
        accion = ''

    if modulo:
        registros = registros.filter(modulo__icontains=modulo)

    if q:
        registros = registros.filter(detalle__icontains=q)

    modulos = (
        RegistroAuditoria.objects.order_by('modulo')
        .values_list('modulo', flat=True)
        .distinct()
    )

    return render(request, 'auditoria/lista_auditoria.html', {
        'registros': registros[:200],
        'acciones': RegistroAuditoria.ACCIONES,
        'accion_actual': accion,
        'modulo_actual': modulo,
        'modulos': modulos,
        'q': q,
    })


@solo_admin
@require_POST
def limpiar_auditoria(request):
    """Elimina todos los registros de auditoría previa confirmación."""
    total = RegistroAuditoria.objects.count()
    RegistroAuditoria.objects.all().delete()
    messages.error(request, f'Se eliminaron {total} registros de auditoría.')
    return redirect('lista_auditoria')
