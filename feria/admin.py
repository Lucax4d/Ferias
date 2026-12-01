"""Registro de los modelos de feria en el panel administrativo."""

from django.contrib import admin

# Register your models here.


from .models import Resena  # noqa: E402


@admin.register(Resena)
class ResenaAdmin(admin.ModelAdmin):
    list_display = ('vendedor', 'user', 'calificacion', 'creada')
    list_filter = ('calificacion',)
