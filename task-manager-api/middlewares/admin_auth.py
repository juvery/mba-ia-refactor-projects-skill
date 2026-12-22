import hmac
from functools import wraps

from flask import current_app, request

from errors import UnauthorizedError


def is_admin_request():
    expected = (current_app.config['ADMIN_TOKEN'] or '').encode()
    sent = request.headers.get('Authorization', '').removeprefix('Bearer ').strip().encode()
    return bool(expected) and hmac.compare_digest(sent, expected)


def require_admin(view):
    @wraps(view)
    def wrapper(*args, **kwargs):
        if not is_admin_request():
            raise UnauthorizedError('Token de administrador ausente ou inválido')
        return view(*args, **kwargs)
    return wrapper
