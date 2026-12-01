"""Rutas de la app usuarios."""

from django.urls import path

from . import views

urlpatterns = [
    path('login/', views.iniciar_sesion, name='login'),
    path('registro/', views.registro, name='registro'),
    path('logout/', views.cerrar_sesion, name='logout'),
    path('perfil/', views.perfil, name='perfil'),
    path('perfil/clave/', views.CambiarClaveView.as_view(), name='cambiar_clave'),
]
