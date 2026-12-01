"""Pruebas del perfil propio y el cambio de contraseña."""

import tempfile
from io import BytesIO

from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from PIL import Image

from carrito.models import Orden
from feria.models import Producto, Puesto, Resena, Ubicacion, Vendedor

from .models import Perfil


def png_de_prueba():
    buffer = BytesIO()
    Image.new('RGB', (10, 10), 'green').save(buffer, format='PNG')
    return buffer.getvalue()


class PerfilTests(TestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls._tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        cls._override = override_settings(MEDIA_ROOT=cls._tmp.name)
        cls._override.enable()

    @classmethod
    def tearDownClass(cls):
        cls._override.disable()
        cls._tmp.cleanup()
        super().tearDownClass()

    def setUp(self):
        self.ana = User.objects.create_user(
            'ana', password='clave12345', first_name='Ana', email='ana@example.cl'
        )
        dueno = User.objects.create_user('dueno', password='clave12345')
        self.vendedor = Vendedor.objects.create(user=dueno, nombre_comercial='Frutas del Valle')
        self.client.force_login(self.ana)

    def datos(self, **extra):
        base = {'first_name': 'Ana', 'last_name': 'Pérez', 'email': 'ana.perez@example.cl'}
        base.update(extra)
        return base

    def test_el_perfil_exige_sesion(self):
        self.client.logout()
        self.assertEqual(self.client.get(reverse('perfil')).status_code, 302)

    def test_el_perfil_muestra_los_datos_del_usuario(self):
        r = self.client.get(reverse('perfil'))
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, '@ana')
        self.assertContains(r, 'Usuario General')

    def test_el_perfil_cuenta_ordenes_y_resenas(self):
        Orden.objects.create(user=self.ana, buy_order='A1', total=1500, estado=Orden.PAGADA)
        Orden.objects.create(user=self.ana, buy_order='A2', total=900, estado=Orden.PENDIENTE)
        Resena.objects.create(vendedor=self.vendedor, user=self.ana, calificacion=5)
        r = self.client.get(reverse('perfil'))
        self.assertEqual(r.context['total_ordenes'], 2)
        self.assertEqual(r.context['ordenes_pagadas'], 1)
        self.assertEqual(r.context['total_gastado'], 1500)
        self.assertEqual(r.context['total_resenas'], 1)

    def test_editar_datos_personales(self):
        r = self.client.post(reverse('perfil'), self.datos())
        self.assertEqual(r.status_code, 302)
        self.ana.refresh_from_db()
        self.assertEqual((self.ana.last_name, self.ana.email), ('Pérez', 'ana.perez@example.cl'))

    def test_no_se_puede_cambiar_el_rol_desde_el_perfil(self):
        self.client.post(reverse('perfil'), self.datos(rol='admin', is_superuser='on', is_staff='on'))
        self.ana.refresh_from_db()
        self.assertEqual(Perfil.objects.get(user=self.ana).rol, Perfil.GENERAL)
        self.assertFalse(self.ana.is_superuser)
        self.assertFalse(self.ana.is_staff)

    def test_subir_foto_de_perfil(self):
        foto = SimpleUploadedFile('yo.png', png_de_prueba(), content_type='image/png')
        r = self.client.post(reverse('perfil'), self.datos(foto=foto))
        self.assertEqual(r.status_code, 302)
        self.assertTrue(Perfil.objects.get(user=self.ana).foto.name.startswith('perfiles/'))

    def test_rechaza_foto_que_no_es_imagen(self):
        falsa = SimpleUploadedFile('yo.png', b'no soy una imagen', content_type='image/png')
        r = self.client.post(reverse('perfil'), self.datos(foto=falsa))
        self.assertEqual(r.status_code, 200)
        self.assertFalse(Perfil.objects.get(user=self.ana).foto)

    def test_el_vendedor_ve_su_panel(self):
        ubicacion = Ubicacion.objects.create(nombre='Feria', direccion='Av. 1')
        puesto = Puesto.objects.create(vendedor=self.vendedor, ubicacion=ubicacion, nombre='Frutas')
        Producto.objects.create(puesto=puesto, nombre='Manzanas', precio=1000, stock=5)
        self.client.force_login(self.vendedor.user)
        r = self.client.get(reverse('perfil'))
        self.assertEqual(r.context['vendedor'], self.vendedor)
        self.assertEqual((r.context['total_puestos'], r.context['total_productos']), (1, 1))

    def test_quien_no_es_vendedor_no_ve_el_panel(self):
        self.assertIsNone(self.client.get(reverse('perfil')).context['vendedor'])

    def test_el_menu_tiene_el_enlace_al_perfil(self):
        self.assertContains(self.client.get(reverse('inicio')), reverse('perfil'))

    def test_cambiar_contrasena(self):
        r = self.client.post(reverse('cambiar_clave'), {
            'old_password': 'clave12345',
            'new_password1': 'NuevaClave#2026',
            'new_password2': 'NuevaClave#2026',
        })
        self.assertRedirects(r, reverse('perfil'), fetch_redirect_response=False)
        self.ana.refresh_from_db()
        self.assertTrue(self.ana.check_password('NuevaClave#2026'))

    def test_cambiar_contrasena_exige_sesion(self):
        self.client.logout()
        self.assertEqual(self.client.get(reverse('cambiar_clave')).status_code, 302)
