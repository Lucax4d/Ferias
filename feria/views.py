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
from .models import Producto, Puesto, Vendedor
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
    """Catálogo público con filtro por categoría y búsqueda."""
    productos = _con_relaciones(Producto.objects.filter(activo=True))
    categoria = request.GET.get('categoria', '')
    q = request.GET.get('q', '').strip()
    if categoria in dict(Producto.CATEGORIAS):
        productos = productos.filter(categoria=categoria)
    else:
        categoria = ''
    if q:
        productos = productos.filter(Q(nombre__icontains=q) | Q(descripcion__icontains=q))
    return render(request, 'feria/producto_catalogo.html', {
        'productos': productos,
        'categorias': Producto.CATEGORIAS,
        'categoria_actual': categoria,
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
            form.save()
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
        puesto.delete()
        messages.success(request, 'Puesto eliminado.')
        return redirect('puesto_lista')
    return render(request, 'feria/puesto_confirmar_eliminar.html', {'puesto': puesto})


def producto_lista(request):
    """Lista de productos activos y, para quien los gestiona, los propios."""
    propios = productos_gestionables(request.user)
    productos = _con_relaciones(Producto.objects.filter(
        Q(activo=True) | Q(pk__in=propios.values('pk'))
    ))
    return render(request, 'feria/producto_lista.html', {
        'productos': productos,
        'gestionables': set(propios.values_list('pk', flat=True)),
        'puede_crear': rol_de(request.user) in (Perfil.ADMIN, Perfil.VENDEDOR),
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
            form.save()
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
            form.save()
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
        producto.delete()
        messages.success(request, 'Producto eliminado.')
        return redirect('producto_lista')
    return render(request, 'feria/producto_confirmar_eliminar.html', {'producto': producto})
