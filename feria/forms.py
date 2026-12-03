"""Formularios de puestos, productos y reseñas."""

from django import forms

from .models import Producto, Puesto, Resena, Ubicacion
from .permisos import puestos_gestionables


class PuestoForm(forms.ModelForm):
    """Formulario de puestos; el número no se ingresa."""
    class Meta:
        model = Puesto
        # El número del puesto lo asigna el sistema, no se ingresa a mano
        fields = ('vendedor', 'ubicacion', 'nombre')

    def __init__(self, *args, es_admin=False, **kwargs):
        super().__init__(*args, **kwargs)
        if not es_admin:
            del self.fields['vendedor']


class ProductoForm(forms.ModelForm):
    """Formulario de productos limitado a los puestos propios."""
    class Meta:
        model = Producto
        fields = (
            'puesto', 'nombre', 'categoria', 'descripcion', 'portada',
            'unidad', 'precio', 'precio_oferta', 'stock', 'activo',
        )

    def __init__(self, *args, user, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['puesto'].queryset = puestos_gestionables(user)
        # Si no se envían, conservan su valor por defecto
        self.fields['categoria'].required = False
        self.fields['unidad'].required = False


class ResenaForm(forms.ModelForm):
    """Formulario de reseñas: calificación y comentario."""
    class Meta:
        model = Resena
        fields = ('calificacion', 'comentario')
        widgets = {
            'calificacion': forms.Select(attrs={'class': 'form-select'}),
            'comentario': forms.Textarea(attrs={'rows': 3, 'class': 'form-control', 'placeholder': 'Cuenta cómo fue tu experiencia con el vendedor...'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        choices = list(self.fields['calificacion'].choices)
        if choices and choices[0][0] == '':
            choices[0] = ('', 'Selecciona una calificación')
            self.fields['calificacion'].choices = choices


class UbicacionForm(forms.ModelForm):
    """Formulario de ubicaciones."""
    class Meta:
        model = Ubicacion
        fields = ('nombre', 'direccion', 'imagen')


from .models import Ubicacion


class UbicacionForm(forms.ModelForm):
    """Formulario de ubicaciones."""
    class Meta:
        model = Ubicacion
        fields = ('nombre', 'direccion', 'imagen')
