"""Vistas de feria: inicio, catálogo, ofertas y CRUD de puestos y productos."""

from django.contrib import messages
from django.db.models import F, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from eventos.models import Evento
from usuarios.decorators import admin_o_vendedor
from usuarios.models import Perfil
from usuarios.roles import rol_de

from .forms import ProductoForm, PuestoForm
from auditoria.models import RegistroAuditoria
from auditoria.utils import registrar_auditoria
from .models import Producto, Puesto, Ubicacion, Vendedor
from .permisos import productos_gestionables, puestos_gestionables


def _con_relaciones(consulta):
    """Trae puesto, vendedor y ubicación en la misma consulta."""
    return consulta.select_related('puesto__vendedor', 'puesto__ubicacion')


def _ofertas():
    """Productos activos con precio de oferta menor al normal."""
    return _con_relaciones(Producto.objects.filter(
        activo=True, precio_oferta__isnull=False, precio_oferta__lt=F('precio')
    ))


def inicio(request):
    """Portada: carrusel de eventos, ofertas y productos destacados."""
    productos = _con_relaciones(Producto.objects.filter(activo=True))[:12]
    eventos = (
        Evento.objects.filter(fecha__gte=timezone.now())
        .select_related('ubicacion')
        .order_by('fecha')[:5]
    )
    return render(request, 'feria/inicio.html', {
        'productos': productos,
        'eventos': eventos,
        'ofertas': _ofertas()[:4],
    })


def producto_catalogo(request):
    """Catálogo público con buscador avanzado, filtros múltiples y ordenamiento."""
    productos = _con_relaciones(Producto.objects.filter(activo=True))
    categoria = request.GET.get('categoria', '').strip()
    ubicacion_id = request.GET.get('ubicacion', '').strip()
    solo_ofertas = request.GET.get('ofertas') == '1'
    en_stock = request.GET.get('stock') == '1'
    orden = request.GET.get('orden', 'recientes').strip()
    q = request.GET.get('q', '').strip()

    if categoria in dict(Producto.CATEGORIAS):
        productos = productos.filter(categoria=categoria)
    else:
        categoria = ''

    if ubicacion_id.isdigit():
        productos = productos.filter(puesto__ubicacion_id=int(ubicacion_id))
    else:
        ubicacion_id = ''

    if solo_ofertas:
        productos = productos.filter(precio_oferta__isnull=False, precio_oferta__lt=F('precio'))

    if en_stock:
        productos = productos.filter(stock__gt=0)

    if q:
        productos = productos.filter(
            Q(nombre__icontains=q)
            | Q(descripcion__icontains=q)
            | Q(puesto__nombre__icontains=q)
            | Q(puesto__vendedor__nombre_comercial__icontains=q)
        )

    ordenamientos = {
        'precio_asc': ('precio_oferta', 'precio'),
        'precio_desc': ('-precio',),
        'nombre': ('nombre',),
        'recientes': ('-pk',),
    }
    if orden not in ordenamientos:
        orden = 'recientes'
    productos = productos.order_by(*ordenamientos[orden])

    eventos = (
        Evento.objects.filter(fecha__gte=timezone.now())
        .select_related('ubicacion')
        .order_by('fecha')[:5]
    )
    return render(request, 'feria/producto_catalogo.html', {
        'eventos': eventos,
        'productos': productos,
        'categorias': Producto.CATEGORIAS,
        'ubicaciones': Ubicacion.objects.order_by('nombre'),
        'categoria_actual': categoria,
        'ubicacion_actual': ubicacion_id,
        'solo_ofertas': solo_ofertas,
        'en_stock': en_stock,
        'orden_actual': orden,
        'q': q,
    })

def ofertas(request):
    """Página con todos los productos en oferta."""
    return render(request, 'feria/producto_ofertas.html', {'productos': _ofertas()})


def producto_detalle(request, pk):
    """Detalle público de un producto activo."""
    producto = get_object_or_404(
        _con_relaciones(Producto.objects.all()), pk=pk, activo=True
    )
    return render(request, 'feria/producto_detalle.html', {'producto': producto})


def puesto_lista(request):
    """Lista pública de puestos; los botones aparecen solo en los propios."""
    puestos = Puesto.objects.select_related('vendedor', 'ubicacion')
    gestionables = set(puestos_gestionables(request.user).values_list('pk', flat=True))
    return render(request, 'feria/puesto_lista.html', {
        'puestos': puestos,
        'gestionables': gestionables,
        'puede_crear': rol_de(request.user) in (Perfil.ADMIN, Perfil.VENDEDOR),
    })


@admin_o_vendedor
def puesto_crear(request):
    """Crea un puesto; el vendedor lo crea a su nombre."""
    es_admin = rol_de(request.user) == Perfil.ADMIN
    vendedor = Vendedor.objects.filter(user=request.user).first()
    if not es_admin and vendedor is None:
        messages.error(request, 'Tu usuario aún no tiene un registro de vendedor.')
        return redirect('puesto_lista')
    if request.method == 'POST':
        form = PuestoForm(request.POST, es_admin=es_admin)
        if form.is_valid():
            puesto = form.save(commit=False)
            if not es_admin:
                puesto.vendedor = vendedor
            puesto.save()
            registrar_auditoria(request, RegistroAuditoria.CREAR, 'Puestos', f'Creó el puesto "{puesto.nombre}" (N° {puesto.numero}).', objeto_id=puesto.pk)
            messages.success(request, 'Puesto creado.')
            return redirect('puesto_lista')
    else:
        form = PuestoForm(es_admin=es_admin)
    return render(request, 'feria/puesto_form.html', {'form': form, 'titulo': 'Nuevo puesto'})


@admin_o_vendedor
def puesto_editar(request, pk):
    """Edita un puesto, solo entre los que el usuario puede gestionar."""
    es_admin = rol_de(request.user) == Perfil.ADMIN
    puesto = get_object_or_404(puestos_gestionables(request.user), pk=pk)
    if request.method == 'POST':
        form = PuestoForm(request.POST, instance=puesto, es_admin=es_admin)
        if form.is_valid():
            editado = form.save()
            registrar_auditoria(request, RegistroAuditoria.EDITAR, 'Puestos', f'Editó el puesto "{editado.nombre}" (N° {editado.numero}).', objeto_id=editado.pk)
            messages.success(request, 'Puesto actualizado.')
            return redirect('puesto_lista')
    else:
        form = PuestoForm(instance=puesto, es_admin=es_admin)
    return render(request, 'feria/puesto_form.html', {'form': form, 'titulo': 'Editar puesto'})


@admin_o_vendedor
def puesto_eliminar(request, pk):
    """Elimina un puesto con confirmación previa."""
    puesto = get_object_or_404(puestos_gestionables(request.user), pk=pk)
    if request.method == 'POST':
        nombre_p = str(puesto)
        pk_p = puesto.pk
        puesto.delete()
        registrar_auditoria(request, RegistroAuditoria.ELIMINAR, 'Puestos', f'Eliminó el puesto "{nombre_p}".', objeto_id=pk_p)
        messages.error(request, 'Puesto eliminado.')
        return redirect('puesto_lista')
    return render(request, 'feria/puesto_confirmar_eliminar.html', {'puesto': puesto})


@admin_o_vendedor
def producto_lista(request):
    """Lista de productos activos y, para quien los gestiona, los propios con alertas de poco stock."""
    propios = productos_gestionables(request.user)
    productos = _con_relaciones(Producto.objects.filter(
        Q(activo=True) | Q(pk__in=propios.values('pk'))
    ))
    umbral_stock = 5
    gestionables_ids = set(propios.values_list('pk', flat=True))
    poco_stock = [
        p for p in productos
        if p.pk in gestionables_ids and p.activo and 0 < p.stock <= umbral_stock
    ]
    agotados = [
        p for p in productos
        if p.pk in gestionables_ids and p.activo and p.stock == 0
    ]
    if request.method == 'GET' and (poco_stock or agotados):
        partes = []
        if poco_stock:
            partes.append(f"{len(poco_stock)} con poco stock (≤ {umbral_stock})")
        if agotados:
            partes.append(f"{len(agotados)} agotados")
        messages.warning(
            request,
            "Alerta de inventario: tienes productos " + " y ".join(partes) + "."
        )
    return render(request, 'feria/producto_lista.html', {
        'productos': productos,
        'gestionables': gestionables_ids,
        'puede_crear': rol_de(request.user) in (Perfil.ADMIN, Perfil.VENDEDOR),
        'umbral_stock': umbral_stock,
        'poco_stock_count': len(poco_stock),
        'agotados_count': len(agotados),
    })

@admin_o_vendedor
def producto_crear(request):
    """Crea un producto en un puesto propio."""
    if not puestos_gestionables(request.user).exists():
        messages.error(request, 'Primero necesitas un puesto para agregar productos.')
        return redirect('puesto_lista')
    if request.method == 'POST':
        form = ProductoForm(request.POST, request.FILES, user=request.user)
        if form.is_valid():
            creado_prod = form.save()
            if creado_prod.activo and creado_prod.stock == 0:
                messages.warning(request, f'Alerta: "{creado_prod.nombre}" quedó sin stock (0).')
            elif creado_prod.activo and creado_prod.stock <= 5:
                messages.warning(request, f'Alerta de poco stock: "{creado_prod.nombre}" tiene solo {creado_prod.stock} disponibles.')
            registrar_auditoria(request, RegistroAuditoria.CREAR, 'Productos', f'Creó el producto "{creado_prod.nombre}" (${creado_prod.precio_final}).', objeto_id=creado_prod.pk)
            messages.success(request, 'Producto creado.')
            return redirect('producto_lista')
    else:
        form = ProductoForm(user=request.user)
    return render(request, 'feria/producto_form.html', {'form': form, 'titulo': 'Nuevo producto'})


@admin_o_vendedor
def producto_editar(request, pk):
    """Edita un producto, solo entre los que el usuario puede gestionar."""
    producto = get_object_or_404(productos_gestionables(request.user), pk=pk)
    if request.method == 'POST':
        form = ProductoForm(request.POST, request.FILES, instance=producto, user=request.user)
        if form.is_valid():
            editado_prod = form.save()
            if editado_prod.activo and editado_prod.stock == 0:
                messages.warning(request, f'Alerta: "{editado_prod.nombre}" quedó sin stock (0).')
            elif editado_prod.activo and editado_prod.stock <= 5:
                messages.warning(request, f'Alerta de poco stock: "{editado_prod.nombre}" tiene solo {editado_prod.stock} disponibles.')
            registrar_auditoria(request, RegistroAuditoria.EDITAR, 'Productos', f'Editó el producto "{editado_prod.nombre}".', objeto_id=editado_prod.pk)
            messages.success(request, 'Producto actualizado.')
            return redirect('producto_lista')
    else:
        form = ProductoForm(instance=producto, user=request.user)
    return render(request, 'feria/producto_form.html', {'form': form, 'titulo': 'Editar producto'})


@admin_o_vendedor
def producto_eliminar(request, pk):
    """Elimina un producto con confirmación previa."""
    producto = get_object_or_404(productos_gestionables(request.user), pk=pk)
    if request.method == 'POST':
        nombre_prod = producto.nombre
        pk_prod = producto.pk
        producto.delete()
        registrar_auditoria(request, RegistroAuditoria.ELIMINAR, 'Productos', f'Eliminó el producto "{nombre_prod}".', objeto_id=pk_prod)
        messages.error(request, 'Producto eliminado.')
        return redirect('producto_lista')
    return render(request, 'feria/producto_confirmar_eliminar.html', {'producto': producto})
