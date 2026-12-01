"""Registro, inicio y cierre de sesión, perfil propio y cambio de contraseña."""

from django.contrib import messages
from django.contrib.auth import get_user_model, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.views import PasswordChangeView
from django.contrib.messages.views import SuccessMessageMixin
from django.db.models import Avg, Sum
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse_lazy
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from carrito.models import Orden
from eventos.models import Asistencia
from feria.models import Producto, Puesto, Resena, Vendedor

from .forms import FotoPerfilForm, RegistroForm, UsuarioForm
from .decorators import solo_admin
from auditoria.models import RegistroAuditoria
from auditoria.utils import registrar_auditoria
from .models import Perfil


def registro(request):
    """Registra un usuario nuevo; siempre queda como Usuario General."""
    if request.user.is_authenticated:
        return redirect('inicio')
    if request.method == 'POST':
        form = RegistroForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, 'Cuenta creada. ¡Bienvenido!')
            return redirect('inicio')
    else:
        form = RegistroForm()
    return render(request, 'usuarios/registro.html', {'form': form})


def iniciar_sesion(request):
    """Inicia sesión y valida que el next sea un destino seguro."""
    if request.user.is_authenticated:
        return redirect('inicio')
    siguiente = request.POST.get('next') or request.GET.get('next') or ''
    if request.method == 'POST':
        form = AuthenticationForm(request, data=request.POST)
        if form.is_valid():
            login(request, form.get_user())
            if siguiente and url_has_allowed_host_and_scheme(
                siguiente, allowed_hosts={request.get_host()}
            ):
                return redirect(siguiente)
            return redirect('inicio')
    else:
        form = AuthenticationForm(request)
    return render(request, 'usuarios/login.html', {'form': form, 'next': siguiente})


@require_POST
def cerrar_sesion(request):
    """Cierra la sesión; solo acepta POST."""
    logout(request)
    messages.info(request, 'Sesión cerrada.')
    return redirect('login')


@login_required
def perfil(request):
    """Perfil propio: datos, foto, estadísticas, eventos y panel de vendedor."""
    user = request.user
    perfil_obj, _ = Perfil.objects.get_or_create(user=user)
    if request.method == 'POST':
        form_usuario = UsuarioForm(request.POST, instance=user)
        form_foto = FotoPerfilForm(request.POST, request.FILES, instance=perfil_obj)
        if form_usuario.is_valid() and form_foto.is_valid():
            form_usuario.save()
            form_foto.save()
            messages.success(request, 'Perfil actualizado.')
            return redirect('perfil')
    else:
        form_usuario = UsuarioForm(instance=user)
        form_foto = FotoPerfilForm(instance=perfil_obj)

    ordenes = Orden.objects.filter(user=user)
    pagadas = ordenes.filter(estado=Orden.PAGADA)
    vendedor = Vendedor.objects.filter(user=user).first()
    contexto = {
        'perfil': perfil_obj,
        'form_usuario': form_usuario,
        'form_foto': form_foto,
        'total_ordenes': ordenes.count(),
        'ordenes_pagadas': pagadas.count(),
        'total_gastado': pagadas.aggregate(total=Sum('total'))['total'] or 0,
        'total_resenas': Resena.objects.filter(user=user).count(),
        'proximos_eventos': Asistencia.objects.filter(
            user=user, evento__fecha__gte=timezone.now()
        ).select_related('evento__ubicacion').order_by('evento__fecha')[:5],
        'vendedor': vendedor,
    }
    if vendedor:
        contexto['total_puestos'] = Puesto.objects.filter(vendedor=vendedor).count()
        contexto['total_productos'] = Producto.objects.filter(puesto__vendedor=vendedor).count()
        contexto['promedio_resenas'] = vendedor.resenas.aggregate(promedio=Avg('calificacion'))['promedio']
    return render(request, 'usuarios/perfil.html', contexto)


class CambiarClaveView(SuccessMessageMixin, PasswordChangeView):
    """Cambio de contraseña con aviso de confirmación."""
    template_name = 'usuarios/cambiar_clave.html'
    success_url = reverse_lazy('perfil')
    success_message = 'Contraseña actualizada.'

@solo_admin
def gestion_usuarios(request):
    """Panel exclusivo del administrador para revisar cuentas y asignar roles."""
    User = get_user_model()
    usuarios = User.objects.select_related('perfil', 'vendedor').order_by('username')
    for u in usuarios:
        Perfil.objects.get_or_create(user=u)
    usuarios = User.objects.select_related('perfil', 'vendedor').order_by('username')
    return render(request, 'usuarios/gestion_usuarios.html', {
        'usuarios': usuarios,
        'roles': Perfil.ROLES,
    })


@solo_admin
@require_POST
def cambiar_rol_usuario(request, pk):
    """Asigna o quita roles a una cuenta y crea ficha de Vendedor si corresponde."""
    User = get_user_model()
    objetivo = get_object_or_404(User, pk=pk)
    nuevo_rol = request.POST.get('rol')
    roles_validos = dict(Perfil.ROLES)

    if nuevo_rol not in roles_validos:
        messages.error(request, 'Rol no válido.')
        return redirect('gestion_usuarios')

    if objetivo == request.user and nuevo_rol != Perfil.ADMIN:
        messages.warning(request, 'No puedes quitarte el rol de Administrador a ti mismo.')
        return redirect('gestion_usuarios')

    perfil_obj, _ = Perfil.objects.get_or_create(user=objetivo)
    rol_anterior = perfil_obj.get_rol_display()
    perfil_obj.rol = nuevo_rol
    perfil_obj.save(update_fields=['rol'])

    if nuevo_rol == Perfil.VENDEDOR:
        Vendedor.objects.get_or_create(
            user=objetivo,
            defaults={'nombre_comercial': objetivo.get_full_name() or objetivo.username}
        )

    registrar_auditoria(
        request,
        RegistroAuditoria.ROL,
        'Usuarios',
        f'Rol de {objetivo.username} cambiado de {rol_anterior} a {roles_validos[nuevo_rol]}.',
        objeto_id=objetivo.pk,
    )
    messages.success(
        request,
        f'Rol de {objetivo.username} actualizado a {roles_validos[nuevo_rol]}.'
    )
    return redirect('gestion_usuarios')
