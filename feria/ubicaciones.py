"""Vistas del CRUD de ubicaciones, solo para el administrador."""

from django import forms
from django.contrib import messages
from django.db.models import ProtectedError
from django.shortcuts import get_object_or_404, redirect, render

from usuarios.decorators import solo_admin
from usuarios.models import Perfil
from usuarios.roles import rol_de

from .models import Ubicacion


class UbicacionForm(forms.ModelForm):
    """Formulario de ubicaciones."""
    class Meta:
        model = Ubicacion
        fields = ('nombre', 'direccion', 'imagen')


def ubicacion_lista(request):
    """Lista pública de ubicaciones."""
    return render(request, 'feria/ubicacion_lista.html', {
        'ubicaciones': Ubicacion.objects.all(),
        'es_admin': rol_de(request.user) == Perfil.ADMIN,
    })


@solo_admin
def ubicacion_crear(request):
    """Crea una ubicación (solo administrador)."""
    if request.method == 'POST':
        form = UbicacionForm(request.POST, request.FILES)
        if form.is_valid():
            form.save()
            messages.success(request, 'Ubicación creada.')
            return redirect('ubicacion_lista')
    else:
        form = UbicacionForm()
    return render(request, 'feria/ubicacion_form.html', {'form': form, 'titulo': 'Nueva ubicación'})


@solo_admin
def ubicacion_editar(request, pk):
    """Edita una ubicación (solo administrador)."""
    ubicacion = get_object_or_404(Ubicacion, pk=pk)
    if request.method == 'POST':
        form = UbicacionForm(request.POST, request.FILES, instance=ubicacion)
        if form.is_valid():
            form.save()
            messages.success(request, 'Ubicación actualizada.')
            return redirect('ubicacion_lista')
    else:
        form = UbicacionForm(instance=ubicacion)
    return render(request, 'feria/ubicacion_form.html', {'form': form, 'titulo': 'Editar ubicación'})


@solo_admin
def ubicacion_eliminar(request, pk):
    """Elimina una ubicación; si tiene puestos o eventos, no se puede."""
    ubicacion = get_object_or_404(Ubicacion, pk=pk)
    if request.method == 'POST':
        try:
            ubicacion.delete()
        except ProtectedError:
            messages.error(request, 'No se puede eliminar: tiene puestos o eventos asociados.')
            return redirect('ubicacion_lista')
        messages.success(request, 'Ubicación eliminada.')
        return redirect('ubicacion_lista')
    return render(request, 'feria/ubicacion_confirmar_eliminar.html', {'ubicacion': ubicacion})
