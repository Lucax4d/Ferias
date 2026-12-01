from django.contrib import admin
from .models import RegistroAuditoria

@admin.register(RegistroAuditoria)
class RegistroAuditoriaAdmin(admin.ModelAdmin):
    list_display = ('creado', 'usuario', 'accion', 'modulo', 'objeto_id', 'detalle')
    list_filter = ('accion', 'modulo', 'creado')
    search_fields = ('detalle', 'usuario__username', 'modulo')
