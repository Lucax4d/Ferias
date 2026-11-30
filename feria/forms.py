from django import forms

from .models import Producto, Puesto, Resena
from .permisos import puestos_gestionables


class PuestoForm(forms.ModelForm):
    class Meta:
        model = Puesto
        # El número del puesto lo asigna el sistema, no se ingresa a mano
        fields = ('vendedor', 'ubicacion', 'nombre')

    def __init__(self, *args, es_admin=False, **kwargs):
        super().__init__(*args, **kwargs)
        if not es_admin:
            del self.fields['vendedor']


class ProductoForm(forms.ModelForm):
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
    class Meta:
        model = Resena
        fields = ('calificacion', 'comentario')
        widgets = {'comentario': forms.Textarea(attrs={'rows': 3})}
