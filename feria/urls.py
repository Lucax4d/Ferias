"""Rutas de la app feria."""

from django.urls import path

from . import resenas, ubicaciones, views

urlpatterns = [
    path('', views.inicio, name='inicio'),
    path('catalogo/', views.producto_catalogo, name='producto_catalogo'),
    path('ofertas/', views.ofertas, name='ofertas'),
    path('puestos/', views.puesto_lista, name='puesto_lista'),
    path('puestos/nuevo/', views.puesto_crear, name='puesto_crear'),
    path('puestos/<int:pk>/editar/', views.puesto_editar, name='puesto_editar'),
    path('puestos/<int:pk>/eliminar/', views.puesto_eliminar, name='puesto_eliminar'),
    path('productos/', views.producto_lista, name='producto_lista'),
    path('productos/nuevo/', views.producto_crear, name='producto_crear'),
    path('productos/<int:pk>/', views.producto_detalle, name='producto_detalle'),
    path('productos/<int:pk>/editar/', views.producto_editar, name='producto_editar'),
    path('productos/<int:pk>/eliminar/', views.producto_eliminar, name='producto_eliminar'),
    path('vendedores/<int:pk>/', resenas.vendedor_detalle, name='vendedor_detalle'),
    path('vendedores/<int:pk>/resenas/nueva/', resenas.resena_crear, name='resena_crear'),
    path('resenas/<int:pk>/eliminar/', resenas.resena_eliminar, name='resena_eliminar'),
    path('ubicaciones/', ubicaciones.ubicacion_lista, name='ubicacion_lista'),
    path('ubicaciones/nueva/', ubicaciones.ubicacion_crear, name='ubicacion_crear'),
    path('ubicaciones/<int:pk>/editar/', ubicaciones.ubicacion_editar, name='ubicacion_editar'),
    path('ubicaciones/<int:pk>/eliminar/', ubicaciones.ubicacion_eliminar, name='ubicacion_eliminar'),
]
