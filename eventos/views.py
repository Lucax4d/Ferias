"""Vistas de eventos: listado, CRUD del administrador y asistencia."""

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Count
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from usuarios.decorators import solo_admin
from usuarios.models import Perfil
from usuarios.roles import rol_de

from .forms import EventoForm
from .models import Asistencia, Evento


def evento_lista(request):
    """Lista pública de eventos con asistentes y estado de inscripción."""
    eventos = Evento.objects.select_related('ubicacion').annotate(
        total=Count('asistencias')
    ).order_by('fecha')

    es_admin = rol_de(request.user) == Perfil.ADMIN
    asistencias_ids = set()
    if request.user.is_authenticated:
        asistencias_ids = set(
            Asistencia.objects.filter(user=request.user).values_list('evento_id', flat=True)
        )

    gestionables = {ev.pk for ev in eventos} if es_admin else set()

    return render(request, 'eventos/evento_lista.html', {
        'eventos': eventos,
        'asistire': asistencias_ids,
        'asistencias_ids': asistencias_ids,
        'gestionables': gestionables,
        'puede_crear': es_admin,
        'es_admin': es_admin,
    })


@solo_admin
def evento_crear(request):
    """Crea un evento (solo administrador)."""
    if request.method == 'POST':
        form = EventoForm(request.POST, request.FILES)
        if form.is_valid():
            form.save()
            messages.success(request, 'Evento creado.')
            return redirect('evento_lista')
    else:
        form = EventoForm()
    return render(request, 'eventos/evento_form.html', {'form': form, 'titulo': 'Nuevo evento'})


@solo_admin
def evento_editar(request, pk):
    """Edita un evento (solo administrador)."""
    evento = get_object_or_404(Evento, pk=pk)
    if request.method == 'POST':
        form = EventoForm(request.POST, request.FILES, instance=evento)
        if form.is_valid():
            form.save()
            messages.success(request, 'Evento actualizado.')
            return redirect('evento_lista')
    else:
        form = EventoForm(instance=evento)
    return render(request, 'eventos/evento_form.html', {'form': form, 'titulo': 'Editar evento'})


@solo_admin
def evento_eliminar(request, pk):
    """Elimina un evento con confirmación (solo administrador)."""
    evento = get_object_or_404(Evento, pk=pk)
    if request.method == 'POST':
        evento.delete()
        messages.error(request, 'Evento eliminado.')
        return redirect('evento_lista')
    return render(request, 'eventos/evento_confirmar_eliminar.html', {'evento': evento})


@login_required
@require_POST
def asistir(request, pk):
    """Inscribe al usuario en un evento sin duplicar."""
    evento = get_object_or_404(Evento, pk=pk)
    Asistencia.objects.get_or_create(evento=evento, user=request.user)
    nombre_evento = getattr(evento, 'titulo', None) or getattr(evento, 'nombre', 'el evento')
    messages.success(request, f'Quedaste inscrito en {nombre_evento}.')
    return redirect('evento_lista')


@login_required
@require_POST
def cancelar_asistencia(request, pk):
    """Cancela la inscripción del propio usuario."""
    Asistencia.objects.filter(evento_id=pk, user=request.user).delete()
    messages.error(request, 'Cancelaste tu asistencia.')
    return redirect('evento_lista')
