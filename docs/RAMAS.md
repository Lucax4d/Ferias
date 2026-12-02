# Ramas y versiones

## Flujo de trabajo

Una rama `feature/*` por funcionalidad, que se integra a `develop` con un merge y, cuando está estable, pasa a `main` con su tag.

## Ramas

| Rama | Descripción |
|---|---|
| main | Versión estable y entregada del proyecto; cada versión lleva su tag |
| develop | Integración: aquí se unen las funcionalidades terminadas antes de pasar a main |
| feature/estructura-proyecto | Estructura inicial: proyecto Django, 4 apps y carpetas de plantillas |
| feature/modelos-carrito-eventos | Modelos de carrito, órdenes, eventos y asistencia, con admin y migraciones |
| feature/roles | Perfil con roles, señal, decorador rol_requerido y permisos por rol |
| feature/vistas-feria | Login, registro, logout y plantilla base.html |
| feature/crud-puestos | CRUD de puestos con vistas de función y control por rol |
| feature/crud-productos | CRUD de productos limitado a los puestos propios |
| feature/carrito | Carrito de compras y creación de órdenes |
| feature/webpay | Pago con Webpay Plus: iniciar, retorno y resultado |
| feature/eventos | CRUD de ubicaciones y eventos, y asistencia de usuarios |
| feature/validacion-final | Datos de ejemplo y matriz de acceso por rol |
| feature/entrega | Configuración de entrega y README final |
| feature/dotenv | Variables de entorno con python-dotenv y credenciales de Webpay en el .env |
| feature/mejoras-ui | Botones más y menos del carrito y formularios con crispy-forms |
| feature/catalogo-visual | Catálogo en tarjetas con imágenes, detalle de producto e íconos |
| feature/resenas-eventos-numeracion | Reseñas a vendedores, carrusel de eventos y numeración automática de puestos |
| feature/ofertas-categorias-perfil | Ofertas, categorías, fruta por kilo, eventos con tipo, imágenes y perfil propio |
| chore/plantillas-readme | Ajustes en plantillas, documentación y README |
| docs/* | Documentación: metodología, seguridad y descripciones del código |

## Versiones (tags)

| Tag | Contenido |
|---|---|
| v0.1.0 | Estructura del proyecto y modelos |
| v0.2.0 | Sistema de roles |
| v0.3.0 | Login y CRUD de puestos y productos |
| v0.4.0 | Carrito y órdenes |
| v0.5.0 | Pago con Webpay |
| v0.6.0 | Ubicaciones y eventos |
| v0.7.0 | Datos de ejemplo y validación por rol |
| v1.0.0 | Entrega final |
| v1.1.0 | Configuración con variables de entorno |
| v1.2.0 | Mejoras de interfaz |
| v1.3.0 | Catálogo visual con imágenes |
| v1.4.0 | Reseñas, carrusel de eventos y numeración de puestos |
| v1.5.0 | Ofertas, categorías, eventos con tipo, imágenes y perfil propio |
| v1.5.1 | Ajustes de interfaz y flujo general |
| 1.5.2 | Refinamiento de permisos, reseñas tras compra y limpieza de alertas en órdenes |
