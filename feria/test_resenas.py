"""Pruebas de las reseñas a vendedores."""

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from carrito.models import DetalleOrden, Orden
from usuarios.models import Perfil

from .models import Producto, Puesto, Resena, Ubicacion, Vendedor


class ResenasTests(TestCase):
    def setUp(self):
        ubicacion = Ubicacion.objects.create(nombre='Feria', direccion='Av. Ejemplo 123')
        self.user_vend = User.objects.create_user('vend', password='clave12345')
        self.user_vend.perfil.rol = Perfil.VENDEDOR
        self.user_vend.perfil.save()
        self.vendedor = Vendedor.objects.create(user=self.user_vend, nombre_comercial='Frutas del Valle')
        puesto = Puesto.objects.create(vendedor=self.vendedor, ubicacion=ubicacion, nombre='Frutas')
        self.producto = Producto.objects.create(puesto=puesto, nombre='Manzanas', precio=1000, stock=10)
        self.ana = User.objects.create_user('ana', password='clave12345')
        self.beto = User.objects.create_user('beto', password='clave12345')
        self.carla = User.objects.create_user('carla', password='clave12345')
        self.admin = User.objects.create_superuser('admin', password='clave12345')
        self.url = reverse('resena_crear', args=[self.vendedor.pk])
        self.compra(self.ana, Orden.PAGADA)
        self.compra(self.carla, Orden.PENDIENTE)

    def compra(self, user, estado):
        orden = Orden.objects.create(
            user=user, buy_order=f'T{user.pk}{estado}'[:26], total=1000, estado=estado
        )
        DetalleOrden.objects.create(
            orden=orden, producto=self.producto, nombre_producto='Manzanas',
            precio_unitario=1000, cantidad=1,
        )
        return orden

    def publicar(self, user, calificacion=5, comentario='Muy buena atención'):
        self.client.force_login(user)
        return self.client.post(self.url, {'calificacion': calificacion, 'comentario': comentario})

    def test_la_pagina_del_vendedor_es_publica(self):
        r = self.client.get(reverse('vendedor_detalle', args=[self.vendedor.pk]))
        self.assertContains(r, 'Frutas del Valle')

    def test_comprador_con_orden_pagada_puede_resenar(self):
        self.publicar(self.ana)
        resena = Resena.objects.get(user=self.ana)
        self.assertEqual((resena.vendedor, resena.calificacion), (self.vendedor, 5))

    def test_quien_no_compro_no_puede_resenar(self):
        self.publicar(self.beto)
        self.assertFalse(Resena.objects.exists())

    def test_una_orden_pendiente_no_habilita_la_resena(self):
        self.publicar(self.carla)
        self.assertFalse(Resena.objects.exists())

    def test_el_vendedor_no_se_resena_a_si_mismo(self):
        self.compra(self.user_vend, Orden.PAGADA)
        self.publicar(self.user_vend)
        self.assertFalse(Resena.objects.exists())

    def test_una_sola_resena_por_comprador(self):
        self.publicar(self.ana)
        self.publicar(self.ana, calificacion=1)
        self.assertEqual(Resena.objects.filter(user=self.ana).count(), 1)
        self.assertEqual(Resena.objects.get(user=self.ana).calificacion, 5)

    def test_calificacion_fuera_de_rango_se_rechaza(self):
        self.publicar(self.ana, calificacion=9)
        self.assertFalse(Resena.objects.exists())

    def test_anonimo_va_al_login(self):
        r = self.client.post(self.url, {'calificacion': 5})
        self.assertEqual(r.status_code, 302)
        self.assertFalse(Resena.objects.exists())

    def test_publicar_exige_post(self):
        self.client.force_login(self.ana)
        self.assertEqual(self.client.get(self.url).status_code, 405)

    def test_la_pagina_muestra_el_total_de_resenas(self):
        self.publicar(self.ana)
        self.compra(self.beto, Orden.PAGADA)
        self.publicar(self.beto, calificacion=3)
        r = self.client.get(reverse('vendedor_detalle', args=[self.vendedor.pk]))
        self.assertContains(r, 'beto')
        self.assertContains(r, 'ana')

    def test_el_autor_elimina_su_resena(self):
        self.publicar(self.ana)
        resena = Resena.objects.get()
        self.client.post(reverse('resena_eliminar', args=[resena.pk]))
        self.assertFalse(Resena.objects.exists())

    def test_no_se_elimina_la_resena_de_otro(self):
        self.publicar(self.ana)
        resena = Resena.objects.get()
        self.client.force_login(self.beto)
        r = self.client.post(reverse('resena_eliminar', args=[resena.pk]))
        self.assertEqual(r.status_code, 403)
        self.assertTrue(Resena.objects.exists())

    def test_el_administrador_puede_eliminar_cualquier_resena(self):
        self.publicar(self.ana)
        resena = Resena.objects.get()
        self.client.force_login(self.admin)
        self.client.post(reverse('resena_eliminar', args=[resena.pk]))
        self.assertFalse(Resena.objects.exists())

    def test_una_orden_pagada_ofrece_resenar_al_vendedor(self):
        orden = Orden.objects.get(user=self.ana)
        self.client.force_login(self.ana)
        r = self.client.get(reverse('orden_detalle', args=[orden.pk]))
        self.assertContains(r, 'Reseñar')
        self.assertContains(r, reverse('vendedor_detalle', args=[self.vendedor.pk]))
