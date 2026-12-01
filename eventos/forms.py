"""Formulario de eventos."""

from django import forms

from .models import Evento


class EventoForm(forms.ModelForm):
    """Formulario de eventos."""
    fecha = forms.DateTimeField(
        widget=forms.DateTimeInput(attrs={'type': 'datetime-local'}, format='%Y-%m-%dT%H:%M'),
        input_formats=['%Y-%m-%dT%H:%M'],
    )

    class Meta:
        model = Evento
        fields = ('nombre', 'tipo', 'descripcion', 'fecha', 'ubicacion', 'imagen')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['tipo'].required = False
