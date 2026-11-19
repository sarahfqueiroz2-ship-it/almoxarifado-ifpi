from functools import wraps
from django.core.exceptions import PermissionDenied


def gerencia_required(view_func):
    @wraps(view_func)
    def _wrapped(request, *args, **kwargs):
        perfil = getattr(request.user, "perfil", None)
        if not request.user.is_authenticated or perfil is None or perfil.papel != "gerencia":
            raise PermissionDenied("Acesso restrito à gerência.")
        return view_func(request, *args, **kwargs)
    return _wrapped