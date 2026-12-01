"""Registro de los modelos de feria en el panel administrativo."""

from django.contrib import admin
from .models import Producto, Puesto, Resena, Ubicacion, Vendedor


@admin.register(Ubicacion)
class UbicacionAdmin(admin.ModelAdmin):
    list_display = ('nombre', 'direccion')
    search_fields = ('nombre', 'direccion')


@admin.register(Vendedor)
class VendedorAdmin(admin.ModelAdmin):
    list_display = ('nombre_comercial', 'user')
    search_fields = ('nombre_comercial', 'user__username')


@admin.register(Puesto)
class PuestoAdmin(admin.ModelAdmin):
    list_display = ('numero', 'nombre', 'vendedor', 'ubicacion')
    list_filter = ('ubicacion',)
    search_fields = ('nombre', 'numero', 'vendedor__nombre_comercial')


@admin.register(Producto)
class ProductoAdmin(admin.ModelAdmin):
    list_display = ('nombre', 'puesto', 'categoria', 'precio', 'precio_oferta', 'stock', 'activo')
    list_filter = ('categoria', 'activo', 'puesto__ubicacion')
    search_fields = ('nombre', 'puesto__nombre', 'puesto__vendedor__nombre_comercial')


@admin.register(Resena)
class ResenaAdmin(admin.ModelAdmin):
    list_display = ('vendedor', 'user', 'calificacion', 'creada')
    list_filter = ('calificacion',)
