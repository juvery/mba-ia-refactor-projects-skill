"""Validadores de entrada compartilhados pelos controllers."""
import re
from datetime import datetime

from config.constants import (
    MAX_PRIORITY, MAX_TITLE_LENGTH, MIN_PASSWORD_LENGTH, MIN_PRIORITY,
    MIN_TITLE_LENGTH, VALID_ROLES, VALID_STATUSES,
)
from errors import ValidationError

EMAIL_PATTERN = re.compile(r'^[a-zA-Z0-9+_.-]+@[a-zA-Z0-9.-]+$')
COLOR_PATTERN = re.compile(r'#[0-9a-fA-F]{6}')
DATE_FORMAT = '%Y-%m-%d'


def require_body(data, allow_empty=False):
    if not isinstance(data, dict) or (not data and not allow_empty):
        raise ValidationError('Dados inválidos')
    return data


def validate_title(value):
    if not isinstance(value, str):
        raise ValidationError('Título inválido')
    if len(value) < MIN_TITLE_LENGTH:
        raise ValidationError('Título muito curto')
    if len(value) > MAX_TITLE_LENGTH:
        raise ValidationError('Título muito longo')
    return value


def validate_description(value):
    if value is not None and not isinstance(value, str):
        raise ValidationError('Descrição inválida')
    return value


def validate_status(value):
    if value not in VALID_STATUSES:
        raise ValidationError('Status inválido')
    return value


def validate_priority(value):
    is_integer = isinstance(value, int) and not isinstance(value, bool)
    if not is_integer or not MIN_PRIORITY <= value <= MAX_PRIORITY:
        raise ValidationError(f'Prioridade deve ser entre {MIN_PRIORITY} e {MAX_PRIORITY}')
    return value


def parse_due_date(value):
    if not value:
        return None
    try:
        return datetime.strptime(value, DATE_FORMAT)
    except (TypeError, ValueError):
        raise ValidationError('Formato de data inválido. Use YYYY-MM-DD') from None


def parse_tags(value):
    """Aceita lista de textos ou texto separado por vírgulas; devolve o texto gravado."""
    if not value:
        return None
    if isinstance(value, str):
        return value
    if isinstance(value, list) and all(isinstance(tag, str) for tag in value):
        return ','.join(value)
    raise ValidationError('Tags inválidas')


def parse_id(value, message):
    """Aceita só id inteiro positivo, como número ou texto de dígitos.

    int(1.5) daria 1 e int(True) daria 1: o vínculo iria para outro registro.
    """
    if isinstance(value, int) and not isinstance(value, bool) and value > 0:
        return value
    if isinstance(value, str) and value.isascii() and value.isdigit() and int(value) > 0:
        return int(value)
    raise ValidationError(message)


def parse_int_filter(value, message):
    """Converte um filtro da query string; vazio significa sem filtro."""
    if not value:
        return None
    try:
        return int(value)
    except ValueError:
        raise ValidationError(message) from None


def validate_name(value):
    if not value or not isinstance(value, str):
        raise ValidationError('Nome é obrigatório')
    return value


def validate_email(value):
    if not isinstance(value, str) or not EMAIL_PATTERN.match(value):
        raise ValidationError('Email inválido')
    return value


def validate_password(value):
    if not isinstance(value, str) or len(value) < MIN_PASSWORD_LENGTH:
        raise ValidationError(f'Senha deve ter no mínimo {MIN_PASSWORD_LENGTH} caracteres')
    return value


def validate_role(value):
    if value not in VALID_ROLES:
        raise ValidationError('Role inválido')
    return value


def validate_active(value):
    if value not in (True, False):
        raise ValidationError('Valor de active inválido')
    return bool(value)


def validate_color(value):
    if value is None:
        return None
    if not isinstance(value, str) or not COLOR_PATTERN.fullmatch(value):
        raise ValidationError('Cor inválida. Use #RRGGBB')
    return value
