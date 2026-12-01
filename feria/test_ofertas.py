"""Pruebas de ofertas, precio por kilo y precio final en la orden."""

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from carrito.models import DetalleOrden, Orden
from usuarios.models import Perfil

from .models import Producto, Puesto, Ubicacion, Vendedor


class OfertasTests(TestCase):
    def setUp(self):
        self.ubicacion = Ubicacion.objects.create(nombre='Feria', direccion='Av. Ejemplo 123')
        self.user_vend = User.objects.create_user('vend', password='clave12345')
        self.user_vend.perfil.rol = Perfil.VENDEDOR
        self.user_vend.perfil.save()
        vendedor = Vendedor.objects.create(user=self.user_vend, nombre_comercial='Frutas del Valle')
        self.puesto = Puesto.objects.create(vendedor=vendedor, ubicacion=self.ubicacion, nombre='Frutas')
        self.oferta = Producto.objects.create(
            puesto=self.puesto, nombre='Mangos', precio=2000, precio_oferta=1500,
            stock=10, unidad=Producto.KILO,
        )
        self.normal = Producto.objects.create(puesto=self.puesto, nombre='Peras', precio=1700, stock=10)
        self.inactiva = Producto.objects.create(
            puesto=self.puesto, nombre='Uvas', precio=2500, precio_oferta=2000, stock=10, activo=False,
        )
        self.ana = User.objects.create_user('ana', password='clave12345')

    def test_precio_final_y_descuento(self):
        self.assertTrue(self.oferta.en_oferta)
        self.assertEqual(self.oferta.precio_final, 1500)
        self.assertEqual(self.oferta.descuento, 25)

    def test_oferta_invalida_no_cuenta(self):
        producto = Producto(puesto=self.puesto, nombre='X', precio=2000, precio_oferta=2500)
        self.assertFalse(producto.en_oferta)
        self.assertEqual(producto.precio_final, 2000)

    def test_formulario_rechaza_oferta_mayor_o_igual(self):
        self.client.force_login(self.user_vend)
        r = self.client.post(reverse('producto_crear'), {
            'puesto': self.puesto.pk, 'nombre': 'Kiwis', 'unidad': 'kg', 'precio': 1000,
            'precio_oferta': 1200, 'stock': 5, 'activo': 'on',
        })
        self.assertEqual(r.status_code, 200)
        self.assertFalse(Producto.objects.filter(nombre='Kiwis').exists())

    def test_pagina_ofertas_solo_con_productos_en_oferta(self):
        r = self.client.get(reverse('ofertas'))
        self.assertContains(r, 'Mangos')
        self.assertNotContains(r, 'Peras')
        self.assertNotContains(r, 'Uvas')

    def test_el_carrito_cobra_el_precio_de_oferta(self):
        self.client.force_login(self.ana)
        url = reverse('agregar_al_carrito', args=[self.oferta.pk])
        self.client.post(url)
        self.client.post(url)
        self.client.post(reverse('crear_orden'))
        orden = Orden.objects.get(user=self.ana)
        self.assertEqual(orden.total, 3000)
        self.assertEqual(orden.detalles.get().precio_unitario, 1500)

    def test_producto_por_kilo_se_muestra_con_kg(self):
        self.assertContains(self.client.get(reverse('producto_catalogo')), '/ kg')

    def test_la_orden_conserva_la_unidad(self):
        self.client.force_login(self.ana)
        self.client.post(reverse('agregar_al_carrito', args=[self.oferta.pk]))
        self.client.post(reverse('crear_orden'))
        self.assertEqual(DetalleOrden.objects.get().unidad, 'kg')

    def test_inicio_muestra_la_seccion_de_ofertas(self):
        r = self.client.get(reverse('inicio'))
        self.assertContains(r, 'Ofertas')
        self.assertContains(r, 'Mangos')

    def test_ubicacion_sin_imagen_usa_la_imagen_por_defecto(self):
        self.assertContains(self.client.get(reverse('ubicacion_lista')), 'ubicacion_por_defecto')
