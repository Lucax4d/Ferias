"""Vistas del carrito y de las órdenes."""

import uuid

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.db.models import F
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from auditoria.models import RegistroAuditoria
from auditoria.utils import registrar_auditoria
from feria.models import Producto
from usuarios.models import Perfil
from usuarios.roles import rol_de

from .models import Carrito, DetalleOrden, ItemCarrito, Orden


def _carrito_de(user):
    """Entrega el carrito del usuario y lo crea si no existe."""
    carrito, _ = Carrito.objects.get_or_create(user=user)
    return carrito


def _ordenes_visibles(user):
    """El administrador ve todas las órdenes; los demás, solo las suyas."""
    if rol_de(user) == Perfil.ADMIN:
        return Orden.objects.all()
    return Orden.objects.filter(user=user)


@login_required
def ver_carrito(request):
    """Muestra el carrito con subtotales y total al precio final."""
    carrito = _carrito_de(request.user)
    items = list(carrito.items.select_related('producto__puesto'))
    for item in items:
        item.subtotal = item.producto.precio_final * item.cantidad
    total = sum(item.subtotal for item in items)
    return render(request, 'carrito/carrito.html', {'items': items, 'total': total})


@login_required
@require_POST
def agregar(request, producto_id):
    """Agrega un producto al carrito sin superar el stock."""
    producto = get_object_or_404(Producto, pk=producto_id, activo=True)
    if producto.stock < 1:
        messages.error(request, f'{producto.nombre} no tiene stock.')
        return redirect('producto_lista')
    item, creado = ItemCarrito.objects.get_or_create(
        carrito=_carrito_de(request.user), producto=producto
    )
    if creado:
        messages.success(request, f'{producto.nombre} agregado al carrito.')
    elif item.cantidad >= producto.stock:
        messages.warning(request, f'No hay más stock de {producto.nombre}.')
    else:
        item.cantidad += 1
        item.save()
        messages.success(request, f'{producto.nombre} agregado al carrito.')
    return redirect('ver_carrito')


@login_required
@require_POST
def quitar(request, item_id):
    """Quita un ítem del carrito."""
    item = get_object_or_404(ItemCarrito, pk=item_id, carrito__user=request.user)
    item.delete()
    messages.error(request, 'Producto quitado del carrito.')
    return redirect('ver_carrito')


@login_required
@require_POST
def crear_orden(request):
    """Crea una orden pendiente y descuenta el stock de forma atómica."""
    with transaction.atomic():
        carrito = _carrito_de(request.user)
        items = list(carrito.items.select_related('producto').order_by('pk'))
        if not items:
            messages.error(request, 'Tu carrito está vacío.')
            return redirect('ver_carrito')

        producto_ids = [i.producto_id for i in items]
        productos = {
            p.id: p
            for p in Producto.objects.select_for_update().filter(id__in=producto_ids)
        }

        for item in items:
            prod = productos.get(item.producto_id)
            if not prod or not prod.activo or item.cantidad > prod.stock:
                messages.error(request, f'No hay stock suficiente de {item.producto.nombre}.')
                return redirect('ver_carrito')

        orden = Orden.objects.create(
            user=request.user,
            buy_order='F' + uuid.uuid4().hex[:20],
            total=sum(productos[i.producto_id].precio_final * i.cantidad for i in items),
        )
        DetalleOrden.objects.bulk_create([
            DetalleOrden(
                orden=orden,
                producto=productos[i.producto_id],
                nombre_producto=productos[i.producto_id].nombre,
                precio_unitario=productos[i.producto_id].precio_final,
                cantidad=i.cantidad,
                unidad=productos[i.producto_id].unidad,
            )
            for i in items
        ])

        for item in items:
            Producto.objects.filter(pk=item.producto_id).update(
                stock=F('stock') - item.cantidad
            )

    registrar_auditoria(
        request,
        RegistroAuditoria.ORDEN,
        'Órdenes',
        f'Creó la orden {orden.buy_order} por ${orden.total}.',
        objeto_id=orden.pk,
    )
    messages.success(request, 'Orden creada. Queda pendiente de pago y stock reservado.')
    return redirect('orden_detalle', pk=orden.pk)


@login_required
@require_POST
def orden_cancelar(request, pk):
    """Cancela una orden pendiente y devuelve el stock a los productos."""
    with transaction.atomic():
        orden = get_object_or_404(
            _ordenes_visibles(request.user).select_for_update(), pk=pk
        )
        if orden.estado != Orden.PENDIENTE:
            messages.warning(request, 'Solo puedes cancelar órdenes pendientes.')
            return redirect('orden_lista')

        detalles = list(orden.detalles.select_related('producto'))
        producto_ids = [d.producto_id for d in detalles]
        list(Producto.objects.select_for_update().filter(id__in=producto_ids))

        for detalle in detalles:
            Producto.objects.filter(pk=detalle.producto_id).update(
                stock=F('stock') + detalle.cantidad
            )

        orden.estado = Orden.CANCELADA
        orden.save(update_fields=['estado'])

    registrar_auditoria(
        request,
        RegistroAuditoria.ORDEN,
        'Órdenes',
        f'Canceló la orden {orden.buy_order} y devolvió stock.',
        objeto_id=orden.pk,
    )
    messages.success(request, f'Orden {orden.buy_order} cancelada; el stock volvió a estar disponible.')
    return redirect('orden_lista')


@login_required
def orden_lista(request):
    """Lista las órdenes visibles para el usuario."""
    ordenes = (
        _ordenes_visibles(request.user)
        .select_related('user')
        .prefetch_related('detalles')
        .order_by('-creada')
    )
    return render(request, 'carrito/orden_lista.html', {'ordenes': ordenes})


@login_required
def orden_detalle(request, pk):
    """Detalle de una orden visible para el usuario."""
    orden = get_object_or_404(_ordenes_visibles(request.user), pk=pk)
    return render(request, 'carrito/orden_detalle.html', {
        'orden': orden,
        'detalles': orden.detalles.select_related('producto__puesto__vendedor'),
    })


@login_required
@require_POST
def incrementar_item(request, item_id):
    """Suma una unidad a un ítem del carrito, hasta el stock."""
    item = get_object_or_404(
        ItemCarrito.objects.select_related('producto'), pk=item_id, carrito__user=request.user
    )
    if not item.producto.activo or item.cantidad >= item.producto.stock:
        messages.warning(request, f'No hay más stock de {item.producto.nombre}.')
    else:
        item.cantidad += 1
        item.save(update_fields=['cantidad'])
    return redirect('ver_carrito')


@login_required
@require_POST
def disminuir_item(request, item_id):
    """Resta una unidad a un ítem; la cantidad mínima es 1."""
    item = get_object_or_404(ItemCarrito, pk=item_id, carrito__user=request.user)
    if item.cantidad > 1:
        item.cantidad -= 1
        item.save(update_fields=['cantidad'])
    else:
        messages.info(request, 'La cantidad mínima es 1. Usa Quitar para sacar el producto.')
    return redirect('ver_carrito')
