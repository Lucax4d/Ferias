"""Pruebas de los datos de ejemplo con imágenes."""

import tempfile
from io import StringIO

from django.core.management import call_command
from django.test import TestCase, override_settings

from eventos.models import Evento
from usuarios.models import Perfil

from .models import Producto, Ubicacion, Vendedor


class DatosEjemploTests(TestCase):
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

    def cargar(self):
        call_command('cargar_datos', stdout=StringIO())

    def test_hay_mas_vendedores_ubicaciones_y_eventos(self):
        self.cargar()
        self.assertGreaterEqual(Vendedor.objects.count(), 10)
        self.assertGreaterEqual(Ubicacion.objects.count(), 8)
        self.assertGreaterEqual(Evento.objects.count(), 9)
        self.assertGreaterEqual(Evento.objects.filter(tipo=Evento.BODEGA).count(), 2)

    def test_hay_fruta_por_kilo_y_ofertas(self):
        self.cargar()
        self.assertGreaterEqual(Producto.objects.filter(unidad=Producto.KILO).count(), 10)
        self.assertGreaterEqual(sum(1 for p in Producto.objects.all() if p.en_oferta), 8)

    def test_hay_ropa_y_articulos_por_categoria(self):
        self.cargar()
        for categoria in ('fruta', 'verdura', 'ropa', 'articulos', 'hogar', 'artesania'):
            with self.subTest(categoria=categoria):
                self.assertTrue(Producto.objects.filter(categoria=categoria).exists())

    def test_todo_tiene_imagen(self):
        self.cargar()
        self.assertTrue(all(p.portada for p in Producto.objects.all()))
        self.assertTrue(all(e.imagen for e in Evento.objects.all()))
        self.assertTrue(all(u.imagen for u in Ubicacion.objects.all()))
        self.assertTrue(all(v.logo for v in Vendedor.objects.all()))
        self.assertTrue(all(p.foto for p in Perfil.objects.all()))

    def test_repetir_el_comando_no_duplica_ni_regenera_imagenes(self):
        self.cargar()
        producto = Producto.objects.order_by('pk').first()
        nombre_imagen = producto.portada.name
        cantidades = (Producto.objects.count(), Evento.objects.count(), Ubicacion.objects.count())
        self.cargar()
        producto.refresh_from_db()
        self.assertEqual(producto.portada.name, nombre_imagen)
        self.assertEqual(
            (Producto.objects.count(), Evento.objects.count(), Ubicacion.objects.count()), cantidades
        )
