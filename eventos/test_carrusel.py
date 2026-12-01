"""Pruebas del carrusel de eventos del inicio."""

import tempfile
from datetime import timedelta
from io import BytesIO

from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone
from PIL import Image

from feria.models import Ubicacion

from .models import Evento


def png_de_prueba():
    buffer = BytesIO()
    Image.new('RGB', (10, 10), 'green').save(buffer, format='PNG')
    return buffer.getvalue()


class CarruselEventosTests(TestCase):
    def setUp(self):
        self.ubicacion = Ubicacion.objects.create(nombre='Feria Dominical', direccion='Av. Ejemplo 123')

    def evento(self, nombre, dias):
        return Evento.objects.create(
            nombre=nombre, fecha=timezone.now() + timedelta(days=dias), ubicacion=self.ubicacion
        )

    def test_el_inicio_muestra_el_carrusel_con_eventos_proximos(self):
        self.evento('Dia de la feria', 7)
        r = self.client.get(reverse('inicio'))
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, 'carruselInicio')

    def test_no_muestra_eventos_pasados(self):
        self.evento('Evento antiguo', -10)
        r = self.client.get(reverse('inicio'))
        self.assertEqual(r.status_code, 200)
        self.assertNotContains(r, 'Evento antiguo')
        self.assertNotContains(r, 'carruselInicio')

    def test_sin_eventos_no_hay_carrusel(self):
        r = self.client.get(reverse('inicio'))
        self.assertEqual(r.status_code, 200)
        self.assertNotContains(r, 'carruselInicio')

    def test_evento_sin_imagen_usa_la_imagen_por_defecto(self):
        self.evento('Dia de la feria', 7)
        r = self.client.get(reverse('inicio'))
        self.assertContains(r, 'bi-calendar-event')


class ImagenEventoTests(TestCase):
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

    def test_el_administrador_crea_un_evento_con_imagen(self):
        ubicacion = Ubicacion.objects.create(nombre='Feria', direccion='Av. Ejemplo 123')
        admin = User.objects.create_superuser('admin', password='clave12345')
        self.client.force_login(admin)
        foto = SimpleUploadedFile('evento.png', png_de_prueba(), content_type='image/png')
        r = self.client.post(reverse('evento_crear'), {
            'nombre': 'Con foto', 'descripcion': '', 'fecha': '2026-12-20T10:00',
            'ubicacion': ubicacion.pk, 'imagen': foto,
        })
        self.assertEqual(r.status_code, 302)
        evento = Evento.objects.get(nombre='Con foto')
        self.assertTrue(bool(evento.imagen.name))
