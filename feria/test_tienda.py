"""Pruebas de categorías y búsqueda en el catálogo."""

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from .models import Producto, Puesto, Ubicacion, Vendedor


class TiendaTests(TestCase):
    def setUp(self):
        ubicacion = Ubicacion.objects.create(nombre='Feria', direccion='Av. Ejemplo 123')
        user = User.objects.create_user('vend', password='clave12345')
        vendedor = Vendedor.objects.create(user=user, nombre_comercial='Moda Norte')
        puesto = Puesto.objects.create(vendedor=vendedor, ubicacion=ubicacion, nombre='Surtido')
        Producto.objects.create(puesto=puesto, nombre='Polera de algodón', categoria='ropa', precio=6990, stock=10)
        Producto.objects.create(
            puesto=puesto, nombre='Manzanas', categoria='fruta', unidad='kg', precio=1800, stock=10,
        )
        self.url = reverse('producto_catalogo')

    def test_filtrar_por_categoria(self):
        r = self.client.get(self.url, {'categoria': 'ropa'})
        self.assertContains(r, 'Polera de algodón')
        self.assertNotContains(r, 'Manzanas')

    def test_buscar_por_nombre(self):
        r = self.client.get(self.url, {'q': 'manz'})
        self.assertContains(r, 'Manzanas')
        self.assertNotContains(r, 'Polera de algodón')

    def test_categoria_invalida_se_ignora(self):
        r = self.client.get(self.url, {'categoria': 'inexistente'})
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, 'Polera de algodón')
        self.assertContains(r, 'Manzanas')

    def test_los_botones_de_categoria_se_muestran(self):
        r = self.client.get(self.url)
        self.assertContains(r, 'Ropa')
        self.assertContains(r, 'Frutas')
