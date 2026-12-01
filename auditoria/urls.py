"""Rutas de la app auditoria."""

from django.urls import path

from . import views

urlpatterns = [
    path('', views.lista_auditoria, name='lista_auditoria'),
    path('limpiar/', views.limpiar_auditoria, name='limpiar_auditoria'),
]
