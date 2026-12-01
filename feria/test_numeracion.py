"""Pruebas de la numeración automática de puestos."""

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from usuarios.models import Perfil

from .models import Puesto, Ubicacion, Vendedor


class NumeracionPuestosTests(TestCase):
    def setUp(self):
        self.a = Ubicacion.objects.create(nombre='Feria Dominical', direccion='Av. Ejemplo 123')
        self.b = Ubicacion.objects.create(nombre='Agroferia', direccion='Calle 1')
        self.user = User.objects.create_user('vend', password='clave12345')
        self.user.perfil.rol = Perfil.VENDEDOR
        self.user.perfil.save()
        self.vendedor = Vendedor.objects.create(user=self.user, nombre_comercial='Vend')

    def crear(self, nombre, ubicacion):
        return Puesto.objects.create(vendedor=self.vendedor, ubicacion=ubicacion, nombre=nombre)

    def test_primer_puesto_recibe_el_numero_uno(self):
        self.assertEqual(self.crear('Frutas', self.a).numero, 1)

    def test_los_numeros_siguen_el_orden_de_creacion(self):
        numeros = [self.crear(n, self.a).numero for n in ('Frutas', 'Verduras', 'Quesos')]
        self.assertEqual(numeros, [1, 2, 3])

    def test_cada_ubicacion_tiene_su_propia_secuencia(self):
        self.crear('Frutas', self.a)
        self.crear('Verduras', self.a)
        self.assertEqual(self.crear('Quesos', self.b).numero, 1)

    def test_el_formulario_no_pide_el_numero(self):
        self.client.force_login(self.user)
        r = self.client.get(reverse('puesto_crear'))
        self.assertNotContains(r, 'name="numero"')

    def test_un_numero_enviado_por_formulario_se_ignora(self):
        self.client.force_login(self.user)
        self.client.post(reverse('puesto_crear'), {
            'ubicacion': self.a.pk, 'nombre': 'Frutas', 'numero': 99,
        })
        self.assertEqual(Puesto.objects.get(nombre='Frutas').numero, 1)

    def test_al_cambiar_de_ubicacion_recibe_un_numero_nuevo(self):
        movido = self.crear('Frutas', self.a)
        self.crear('Verduras', self.b)
        movido.ubicacion = self.b
        movido.save()
        movido.refresh_from_db()
        self.assertEqual(movido.numero, 2)

    def test_al_editar_sin_cambiar_ubicacion_conserva_el_numero(self):
        self.crear('Frutas', self.a)
        segundo = self.crear('Verduras', self.a)
        self.client.force_login(self.user)
        self.client.post(reverse('puesto_editar', args=[segundo.pk]), {
            'ubicacion': self.a.pk, 'nombre': 'Verduras frescas',
        })
        segundo.refresh_from_db()
        self.assertEqual((segundo.nombre, segundo.numero), ('Verduras frescas', 2))
