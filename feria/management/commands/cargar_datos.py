"""Comando que carga datos de ejemplo con imágenes."""

import io
import textwrap
from datetime import timedelta

from django.contrib.auth.models import User
from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone
from django.utils.text import slugify
from PIL import Image, ImageDraw, ImageFont

from eventos.models import Evento
from usuarios.models import Perfil

from feria.models import Producto, Puesto, Ubicacion, Vendedor

COLORES = ['2C7A3F', 'F28C28', 'B03A2E', '1E6091', '7B2D8E', '2E8B8B', '8C6D1F', 'C2185B']

# Las direcciones son referenciales: edítalas desde /ubicaciones/ si quieres las reales.
UBICACIONES = [
    ('Feria Dominical', 'Sector centro de Arica (dirección referencial)'),
    ('Agroferia Azapa', 'Valle de Azapa, Arica (dirección referencial)'),
    ('Terminal Agropecuario', 'Sector Terminal Agropecuario, Arica (dirección referencial)'),
    ('Plaza Colón', 'Plaza Colón, centro de Arica (dirección referencial)'),
    ('Playa Chinchorro', 'Costanera de Playa Chinchorro, Arica (dirección referencial)'),
    ('Valle de Lluta', 'Valle de Lluta, Arica (dirección referencial)'),
    ('Parque Centenario', 'Parque Centenario, Arica (dirección referencial)'),
    ('Paseo Bolognesi', 'Paseo Bolognesi, centro de Arica (dirección referencial)'),
]

# usuario, negocio, teléfono, ubicación, puesto, productos:
# (nombre, categoría, unidad, precio, precio de oferta, stock, descripción)
VENDEDORES = [
    ('vendedor1', 'Frutas del Valle', '+56 9 1111 1111', 'Feria Dominical', 'Frutas', [
        ('Manzanas', 'fruta', 'kg', 1800, 1500, 40, 'Manzanas dulces y crocantes, ideales para el postre.'),
        ('Naranjas', 'fruta', 'kg', 1200, None, 60, 'Naranjas jugosas, perfectas para jugo natural.'),
        ('Paltas', 'fruta', 'kg', 5500, 4500, 25, 'Paltas cremosas en su punto.'),
        ('Plátanos', 'fruta', 'kg', 1500, None, 50, 'Plátanos maduros de buen tamaño.'),
    ]),
    ('vendedor2', 'Verduras Azapa', '+56 9 2222 2222', 'Agroferia Azapa', 'Verduras', [
        ('Lechugas', 'verdura', 'un', 800, None, 30, 'Lechugas frescas cosechadas esa mañana.'),
        ('Tomates', 'verdura', 'kg', 1800, 1400, 35, 'Tomates del valle, firmes y sabrosos.'),
        ('Choclos', 'verdura', 'un', 500, None, 40, 'Choclos tiernos para humitas y ensaladas.'),
    ]),
    ('vendedor3', 'Frutas de Lluta', '+56 9 3333 3333', 'Valle de Lluta', 'Frutas tropicales', [
        ('Mangos', 'fruta', 'kg', 3200, 2700, 30, 'Mangos dulces del valle.'),
        ('Guayabas', 'fruta', 'kg', 2800, None, 25, 'Guayabas aromáticas para jugos y mermeladas.'),
        ('Maracuyá', 'fruta', 'kg', 3500, 3000, 20, 'Maracuyá de pulpa intensa.'),
    ]),
    ('vendedor4', 'Frutería Chinchorro', '+56 9 4444 4444', 'Playa Chinchorro', 'Frutas de temporada', [
        ('Uvas', 'fruta', 'kg', 2500, 2000, 45, 'Uvas sin pepas, dulces y firmes.'),
        ('Limones', 'fruta', 'kg', 1600, None, 50, 'Limones jugosos para todo el año.'),
        ('Sandías', 'fruta', 'un', 3500, 2990, 20, 'Sandías grandes y refrescantes.'),
    ]),
    ('vendedor5', 'Olivos de Azapa', '+56 9 5555 5555', 'Terminal Agropecuario', 'Aceitunas y frutos secos', [
        ('Aceitunas de Azapa', 'fruta', 'kg', 4500, 3900, 30, 'Aceitunas del valle, aliñadas a la manera tradicional.'),
        ('Pasas rubias', 'fruta', 'kg', 5200, None, 15, 'Pasas rubias dulces, ideales para repostería.'),
    ]),
    ('vendedor6', 'Frutas del Centro', '+56 9 6666 6666', 'Plaza Colón', 'Frutas frescas', [
        ('Peras', 'fruta', 'kg', 1700, None, 35, 'Peras maduras y jugosas.'),
        ('Duraznos', 'fruta', 'kg', 2200, 1900, 28, 'Duraznos de temporada.'),
        ('Kiwis', 'fruta', 'kg', 3000, None, 20, 'Kiwis ácidos y llenos de vitamina C.'),
    ]),
    ('vendedor7', 'Moda Norte', '+56 9 7777 7777', 'Parque Centenario', 'Ropa', [
        ('Polera de algodón', 'ropa', 'un', 6990, 4990, 40, 'Polera 100% algodón, varios colores.'),
        ('Jeans clásicos', 'ropa', 'un', 14990, 11990, 25, 'Jeans de corte recto y tela resistente.'),
        ('Polerón con capucha', 'ropa', 'un', 12990, 9990, 20, 'Polerón abrigado con capucha y bolsillo canguro.'),
        ('Chal de alpaca', 'ropa', 'un', 19990, None, 12, 'Chal suave y liviano para las noches frescas.'),
        ('Gorro de lana', 'ropa', 'un', 5990, None, 30, 'Gorro de lana tejido, talla única.'),
    ]),
    ('vendedor8', 'Artesanías Andinas', '+56 9 8888 8888', 'Paseo Bolognesi', 'Artesanía', [
        ('Cerámica pintada', 'artesania', 'un', 8990, None, 15, 'Pieza de cerámica pintada a mano.'),
        ('Poncho tejido', 'artesania', 'un', 24990, 21990, 8, 'Poncho tejido en telar con diseños andinos.'),
        ('Bolsa tejida', 'artesania', 'un', 6990, None, 20, 'Bolsa tejida resistente para el día a día.'),
        ('Llavero artesanal', 'artesania', 'un', 1990, None, 60, 'Llavero hecho a mano, un recuerdo de Arica.'),
    ]),
    ('vendedor9', 'Bazar Don Lucho', '+56 9 9999 9999', 'Feria Dominical', 'Bazar y hogar', [
        ('Set de ollas', 'hogar', 'un', 29990, 24990, 10, 'Set de cinco ollas de aluminio con tapa.'),
        ('Toallas de baño', 'hogar', 'un', 7990, None, 30, 'Toallas de algodón absorbentes.'),
        ('Sábanas de algodón', 'hogar', 'un', 15990, None, 18, 'Juego de sábanas de dos plazas.'),
        ('Termo 1 litro', 'hogar', 'un', 9990, 7990, 25, 'Termo de acero que mantiene el calor por horas.'),
    ]),
    ('vendedor10', 'Accesorios Costa', '+56 9 1010 1010', 'Playa Chinchorro', 'Artículos de playa', [
        ('Gafas de sol', 'articulos', 'un', 7990, 5990, 35, 'Gafas con filtro UV.'),
        ('Sombrero de paja', 'articulos', 'un', 6990, None, 28, 'Sombrero de paja de ala ancha.'),
        ('Bolso playero', 'articulos', 'un', 9990, 7990, 20, 'Bolso amplio para llevar todo a la playa.'),
        ('Botella térmica', 'articulos', 'un', 8990, None, 30, 'Botella térmica de 750 ml.'),
    ]),
]

# nombre, descripción, días desde hoy, ubicación, tipo
EVENTOS = [
    ('Día de la Feria', 'Actividades para toda la familia.', 7, 'Feria Dominical', 'feria'),
    ('Gran Venta de Bodega de Ropa', 'Ropa de temporada con hasta 50% de descuento.', 10, 'Parque Centenario', 'bodega'),
    ('Festival de la Fruta de Azapa', 'Degustaciones y música en vivo.', 14, 'Agroferia Azapa', 'feria'),
    ('Liquidación de Bazar y Hogar', 'Ollas, toallas y sábanas a precio de liquidación.', 17, 'Feria Dominical', 'liquidacion'),
    ('Feria Gastronómica del Valle', 'Comida típica y productos del valle.', 21, 'Valle de Lluta', 'gastronomia'),
    ('Domingo Familiar en Chinchorro', 'Feria frente al mar con juegos para niños.', 28, 'Playa Chinchorro', 'familiar'),
    ('Venta de Bodega: Artículos de Playa', 'Gafas, sombreros y bolsos a precios de bodega.', 31, 'Playa Chinchorro', 'bodega'),
    ('Mercado de Artesanía Andina', 'Artesanos locales y talleres abiertos.', 35, 'Paseo Bolognesi', 'cultural'),
    ('Concurso de la Mejor Fruta', 'Los vendedores compiten por la mejor fruta de la feria.', 42, 'Terminal Agropecuario', 'feria'),
]


def crear_png(texto, ancho, alto, color):
    """Imagen de ejemplo: fondo de color con el nombre. Se reemplaza por fotos reales desde el admin."""
    base = tuple(int(color[i:i + 2], 16) for i in (0, 2, 4))
    claro = tuple(int(c + (255 - c) * 0.25) for c in base)
    img = Image.new('RGB', (ancho, alto), base)
    dib = ImageDraw.Draw(img)
    dib.ellipse((int(ancho * 0.55), -int(alto * 0.2), int(ancho * 1.1), int(alto * 0.7)), fill=claro)
    dib.ellipse((-int(ancho * 0.1), int(alto * 0.55), int(ancho * 0.35), int(alto * 1.15)), fill=claro)
    tam = max(24, alto // 8)
    contenido = '\n'.join(textwrap.wrap(texto, max(8, int(ancho * 0.8 / (tam * 0.55)))) or [texto])
    try:
        fuente = ImageFont.load_default(size=tam)
        caja = dib.multiline_textbbox((0, 0), contenido, font=fuente, align='center')
        pos = ((ancho - (caja[2] - caja[0])) / 2 - caja[0], (alto - (caja[3] - caja[1])) / 2 - caja[1])
    except (TypeError, OSError, ValueError):
        fuente = ImageFont.load_default()
        pos = (ancho * 0.1, alto * 0.45)
    dib.multiline_text(pos, contenido, font=fuente, fill='white', align='center')
    buffer = io.BytesIO()
    img.save(buffer, format='PNG')
    return buffer.getvalue()


class Command(BaseCommand):
    help = 'Carga datos de ejemplo con imágenes. Se puede ejecutar varias veces sin duplicar.'

    def add_arguments(self, parser):
        parser.add_argument('--password', default='clave12345',
                            help='Contraseña de los usuarios de ejemplo (solo para pruebas)')
        parser.add_argument('--sin-imagenes', action='store_true',
                            help='No genera imágenes de ejemplo')

    @transaction.atomic
    def handle(self, *args, **opciones):
        clave = opciones['password']
        con_imagenes = not opciones['sin_imagenes']
        contador = {'n': 0}

        def imagen(campo, nombre, texto, ancho, alto):
            contador['n'] += 1
            if con_imagenes and not campo:
                datos = crear_png(texto, ancho, alto, COLORES[contador['n'] % len(COLORES)])
                campo.save(slugify(nombre) + '.png', ContentFile(datos), save=True)

        def usuario(nombre, rol, superusuario=False):
            user, creado = User.objects.get_or_create(
                username=nombre,
                defaults={'is_staff': superusuario, 'is_superuser': superusuario},
            )
            if creado:
                user.set_password(clave)
                user.save()
            perfil, _ = Perfil.objects.get_or_create(user=user)
            perfil.rol = rol
            perfil.save()
            imagen(perfil.foto, 'perfil-' + nombre, nombre, 400, 400)
            return user

        usuario('admin', Perfil.ADMIN, superusuario=True)
        usuario('cliente1', Perfil.GENERAL)
        usuario('cliente2', Perfil.GENERAL)

        ubicaciones = {}
        for nombre, direccion in UBICACIONES:
            ubicacion = Ubicacion.objects.get_or_create(nombre=nombre, defaults={'direccion': direccion})[0]
            imagen(ubicacion.imagen, 'ubicacion-' + nombre, nombre, 800, 500)
            ubicaciones[nombre] = ubicacion

        for usuario_vendedor, comercial, telefono, sitio, nombre_puesto, productos in VENDEDORES:
            user = usuario(usuario_vendedor, Perfil.VENDEDOR)
            vendedor = Vendedor.objects.get_or_create(
                user=user, defaults={'nombre_comercial': comercial, 'telefono': telefono}
            )[0]
            imagen(vendedor.logo, 'logo-' + comercial, comercial, 400, 400)
            puesto = Puesto.objects.get_or_create(
                vendedor=vendedor, ubicacion=ubicaciones[sitio], nombre=nombre_puesto
            )[0]
            for nombre, categoria, unidad, precio, oferta, stock, descripcion in productos:
                producto = Producto.objects.update_or_create(
                    puesto=puesto, nombre=nombre,
                    defaults={
                        'categoria': categoria, 'unidad': unidad, 'precio': precio,
                        'precio_oferta': oferta, 'stock': stock, 'descripcion': descripcion,
                        'activo': True,
                    },
                )[0]
                imagen(producto.portada, 'producto-' + nombre, nombre, 800, 600)

        for nombre, descripcion, dias, sitio, tipo in EVENTOS:
            evento = Evento.objects.get_or_create(
                nombre=nombre,
                defaults={
                    'descripcion': descripcion,
                    'fecha': timezone.now() + timedelta(days=dias),
                    'ubicacion': ubicaciones[sitio],
                    'tipo': tipo,
                },
            )[0]
            imagen(evento.imagen, 'evento-' + nombre, nombre, 1200, 400)

        self.stdout.write(self.style.SUCCESS(
            'Datos cargados. Usuarios: admin, cliente1, cliente2 y vendedor1 a vendedor10 '
            f'(contraseña: {clave})'
        ))
