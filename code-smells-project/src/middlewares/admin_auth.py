import hmac
from functools import wraps

from flask import current_app, request

from src.errors import UnauthorizedError


def _token_admin_valido():
    esperado = (current_app.config["SETTINGS"].ADMIN_TOKEN or "").encode()
    enviado = request.headers.get("Authorization", "").removeprefix("Bearer ").strip().encode()
    return bool(esperado) and hmac.compare_digest(enviado, esperado)


def require_admin(view):
    @wraps(view)
    def wrapper(*args, **kwargs):
        if not _token_admin_valido():
            raise UnauthorizedError("Token de administrador ausente ou inválido")
        return view(*args, **kwargs)
    return wrapper
