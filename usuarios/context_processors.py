from .roles import rol_de


def contexto_usuario(request):
    return {"rol_actual": rol_de(request.user)}
