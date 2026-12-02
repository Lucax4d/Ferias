"""Vistas del pago con Webpay: iniciar, retorno y resultado."""

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.db.models import F
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST

from feria.models import Producto

from . import webpay
from .models import ItemCarrito, Orden
from .views import _ordenes_visibles


def _devolver_stock_orden(orden):
    """Devuelve el stock reservado de una orden bloqueando sus productos."""
    detalles = list(orden.detalles.select_related('producto'))
    producto_ids = [d.producto_id for d in detalles if d.producto_id]
    if producto_ids:
        list(Producto.objects.select_for_update().filter(id__in=producto_ids))
    for d in detalles:
        if d.producto_id:
            Producto.objects.filter(pk=d.producto_id).update(
                stock=F('stock') + d.cantidad
            )


@login_required
@require_POST
def iniciar_pago(request, pk):
    """Crea la transacción en Webpay y redirige al formulario de pago."""
    # Solo el dueño paga su orden (ni siquiera el administrador paga las ajenas).
    orden = get_object_or_404(Orden, pk=pk, user=request.user)
    if orden.estado != Orden.PENDIENTE:
        messages.error(request, 'Esta orden ya fue procesada.')
        return redirect('orden_detalle', pk=orden.pk)
    return_url = request.build_absolute_uri(reverse('webpay_retorno'))
    try:
        respuesta = webpay.crear_transaccion(orden, return_url)
    except Exception:
        messages.error(request, 'No pudimos conectar con Webpay. Intenta nuevamente.')
        return redirect('orden_detalle', pk=orden.pk)
    orden.token_webpay = respuesta['token']
    orden.save(update_fields=['token_webpay'])
    return render(request, 'carrito/pago_redireccion.html', {
        'url': respuesta['url'],
        'token': respuesta['token'],
    })


@csrf_exempt  # Transbank no puede enviar nuestro token CSRF; la autenticidad se valida con commit
def retorno(request):
    """Retorno de Webpay: confirma el pago, libera o conserva stock y vacía el carrito."""
    datos = request.POST if request.method == 'POST' else request.GET
    token = datos.get('token_ws')

    # Pago anulado, tiempo agotado o error en el formulario: no se confirma.
    if 'TBK_TOKEN' in datos or not token:
        orden_base = Orden.objects.filter(
            buy_order=datos.get('TBK_ORDEN_COMPRA', ''), estado=Orden.PENDIENTE
        ).first()
        if orden_base is None:
            return redirect('inicio')
        with transaction.atomic():
            orden = Orden.objects.select_for_update().get(pk=orden_base.pk)
            if orden.estado == Orden.PENDIENTE:
                _devolver_stock_orden(orden)
                orden.estado = Orden.RECHAZADA
                orden.save(update_fields=['estado'])
        return redirect('pago_resultado', pk=orden.pk)

    orden_base = Orden.objects.filter(token_webpay=token).first()
    if orden_base is None:
        messages.error(request, 'Transacción desconocida.')
        return redirect('inicio')
    if orden_base.estado != Orden.PENDIENTE:
        return redirect('pago_resultado', pk=orden_base.pk)

    try:
        resp = webpay.confirmar(token)
    except Exception:
        messages.error(request, 'No pudimos confirmar el pago con Webpay.')
        return redirect('pago_resultado', pk=orden_base.pk)

    aprobado = (
        resp.get('status') == 'AUTHORIZED'
        and resp.get('response_code') == 0
        and resp.get('buy_order') == orden_base.buy_order
        and resp.get('amount') == orden_base.total
    )
    with transaction.atomic():
        orden = Orden.objects.select_for_update().get(pk=orden_base.pk)
        if orden.estado == Orden.PENDIENTE:
            if aprobado:
                orden.estado = Orden.PAGADA
                orden.codigo_autorizacion = str(resp.get('authorization_code', ''))[:20]
                orden.save(update_fields=['estado', 'codigo_autorizacion'])
                ItemCarrito.objects.filter(carrito__user=orden.user).delete()
            else:
                _devolver_stock_orden(orden)
                orden.estado = Orden.RECHAZADA
                orden.save(update_fields=['estado'])
    return redirect('pago_resultado', pk=orden.pk)


@login_required
def resultado(request, pk):
    """Muestra si el pago fue aprobado, rechazado o sigue pendiente."""
    orden = get_object_or_404(_ordenes_visibles(request.user), pk=pk)
    return render(request, 'carrito/pago_resultado.html', {'orden': orden})
