"""Registro de eventos y asistencias en el panel administrativo."""

from django.contrib import admin
from django.contrib import admin
from .models import Evento, Asistencia

admin.site.register(Evento)
admin.site.register(Asistencia)