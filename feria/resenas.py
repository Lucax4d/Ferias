"""Reseñas de compradores a vendedores y página pública del vendedor."""

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db.models import Avg, Count
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from carrito.models import DetalleOrden, Orden
from usuarios.models import Perfil
from usuarios.roles import rol_de

from .forms import ResenaForm
from .models import Producto, Resena, Vendedor


def puede_resenar(user, vendedor):
    """Solo reseña quien pagó una orden con productos de ese vendedor, y no es el propio vendedor."""
    if not user.is_authenticated or vendedor.user_id == user.pk:
        return False
    return DetalleOrden.objects.filter(
        orden__user=user,
        orden__estado=Orden.PAGADA,
        producto__puesto__vendedor=vendedor,
    ).exists()


def vendedor_detalle(request, pk):
    """Página pública del vendedor con sus productos y reseñas."""
    vendedor = get_object_or_404(Vendedor, pk=pk)
    resenas = vendedor.resenas.select_related('user')
    resumen = resenas.aggregate(promedio=Avg('calificacion'), total=Count('id'))
    productos = Producto.objects.filter(
        puesto__vendedor=vendedor, activo=True
    ).select_related('puesto__vendedor', 'puesto__ubicacion')
    ya_reseno = request.user.is_authenticated and resenas.filter(user=request.user).exists()
    puede = puede_resenar(request.user, vendedor) and not ya_reseno
    return render(request, 'feria/vendedor_detalle.html', {
        'vendedor': vendedor,
        'productos': productos,
        'resenas': resenas,
        'promedio': resumen['promedio'],
        'total': resumen['total'],
        'form': ResenaForm() if puede else None,
        'ya_reseno': ya_reseno,
        'es_admin': rol_de(request.user) == Perfil.ADMIN,
    })


@login_required
@require_POST
def resena_crear(request, pk):
    """Publica una reseña si el usuario pagó una compra del vendedor."""
    vendedor = get_object_or_404(Vendedor, pk=pk)
    if not puede_resenar(request.user, vendedor):
        messages.error(request, 'Solo puedes reseñar a vendedores a los que les pagaste una compra.')
        return redirect('vendedor_detalle', pk=vendedor.pk)
    if Resena.objects.filter(vendedor=vendedor, user=request.user).exists():
        messages.warning(request, 'Ya dejaste una reseña para este vendedor.')
        return redirect('vendedor_detalle', pk=vendedor.pk)
    form = ResenaForm(request.POST)
    if form.is_valid():
        resena = form.save(commit=False)
        resena.vendedor = vendedor
        resena.user = request.user
        resena.save()
        messages.success(request, 'Gracias por tu reseña.')
    else:
        messages.error(request, 'Revisa la calificación: debe ser un valor de 1 a 5.')
    return redirect('vendedor_detalle', pk=vendedor.pk)


@login_required
@require_POST
def resena_eliminar(request, pk):
    """Elimina una reseña; solo su autor o el administrador."""
    resena = get_object_or_404(Resena, pk=pk)
    # La puede borrar su autor o el administrador
    if resena.user_id != request.user.pk and rol_de(request.user) != Perfil.ADMIN:
        raise PermissionDenied
    vendedor_id = resena.vendedor_id
    resena.delete()
    messages.error(request, 'Reseña eliminada.')
    return redirect('vendedor_detalle', pk=vendedor_id)
