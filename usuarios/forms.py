"""Formularios de registro y de edición del perfil."""

from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User

from .models import Perfil


class RegistroForm(UserCreationForm):
    """Registro de usuarios; no permite elegir el rol."""
    email = forms.EmailField(required=True)

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ('username', 'email')


class UsuarioForm(forms.ModelForm):
    """Datos personales editables. El rol no está aquí: solo el administrador lo cambia."""

    class Meta:
        model = User
        fields = ('first_name', 'last_name', 'email')
        labels = {'first_name': 'Nombre', 'last_name': 'Apellido', 'email': 'Correo electrónico'}


class FotoPerfilForm(forms.ModelForm):
    """Formulario de la foto de perfil."""
    class Meta:
        model = Perfil
        fields = ('foto',)
        labels = {'foto': 'Foto de perfil'}
