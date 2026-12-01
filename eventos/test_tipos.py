"""Pruebas de los tipos de evento."""

from datetime import timedelta

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from feria.models import Ubicacion

from .models import Evento


class TiposDeEventoTests(TestCase):
    def setUp(self):
        self.ubicacion = Ubicacion.objects.create(nombre='Parque Centenario', direccion='Arica')
        self.evento = Evento.objects.create(
            nombre='Gran Venta de Ropa', tipo=Evento.BODEGA,
            fecha=timezone.now() + timedelta(days=5), ubicacion=self.ubicacion,
        )

    def test_la_lista_renderiza_eventos(self):
        r = self.client.get(reverse('evento_lista'))
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, 'Parque Centenario')

    def test_el_carrusel_renderiza_en_inicio(self):
        r = self.client.get(reverse('inicio'))
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, 'carruselInicio')

    def test_admin_crea_un_evento_de_venta_de_bodega(self):
        admin = User.objects.create_superuser('admin', password='clave12345')
        self.client.force_login(admin)
        r = self.client.post(reverse('evento_crear'), {
            'nombre': 'Bodega de Verano', 'tipo': 'bodega', 'descripcion': '',
            'fecha': '2026-12-20T10:00', 'ubicacion': self.ubicacion.pk,
        })
        self.assertEqual(r.status_code, 302)
        self.assertEqual(Evento.objects.get(nombre='Bodega de Verano').tipo, Evento.BODEGA)
