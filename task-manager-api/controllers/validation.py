"""Validadores de entrada compartilhados pelos controllers."""
import re
from datetime import datetime

from config.constants import (
    MAX_PRIORITY, MAX_TITLE_LENGTH, MIN_PASSWORD_LENGTH, MIN_PRIORITY,
    MIN_TITLE_LENGTH, SQLITE_INT_MAX, VALID_ROLES, VALID_STATUSES,
)
from errors import ValidationError

EMAIL_PATTERN = re.compile(r'^[a-zA-Z0-9+_.-]+@[a-zA-Z0-9.-]+$')
COLOR_PATTERN = re.compile(r'#[0-9a-fA-F]{6}')
DATE_FORMAT = '%Y-%m-%d'


def require_utf8(value, message):
    """Recusa texto que não pode ser gravado em UTF-8, como um surrogate isolado (\\ud800)."""
    try:
        value.encode('utf-8')
    except UnicodeEncodeError:
        raise ValidationError(message) from None
    return value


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
    return require_utf8(value, 'Título inválido')


def validate_description(value):
    if value is not None and not isinstance(value, str):
        raise ValidationError('Descrição inválida')
    return value if value is None else require_utf8(value, 'Descrição inválida')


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
        return require_utf8(value, 'Tags inválidas')
    if isinstance(value, list) and all(isinstance(tag, str) for tag in value):
        return require_utf8(','.join(value), 'Tags inválidas')
    raise ValidationError('Tags inválidas')


def parse_id(value, message):
    """Aceita só id inteiro positivo que o SQLite guarda, como número ou texto de dígitos.

    int(1.5) daria 1 e int(True) daria 1: o vínculo iria para outro registro.
    Acima de SQLITE_INT_MAX, a consulta falharia com OverflowError (500).
    Texto com mais dígitos que o limite de conversão do Python dá ValueError.
    """
    if isinstance(value, str) and value.isascii() and value.isdigit():
        try:
            value = int(value)
        except ValueError:
            raise ValidationError(message) from None
    if isinstance(value, int) and not isinstance(value, bool) and 0 < value <= SQLITE_INT_MAX:
        return value
    raise ValidationError(message)


def parse_int_filter(value, message):
    """Converte um filtro da query string; vazio significa sem filtro."""
    if not value:
        return None
    try:
        number = int(value)
    except ValueError:
        raise ValidationError(message) from None
    if abs(number) > SQLITE_INT_MAX:
        raise ValidationError(message)
    return number


def validate_name(value):
    if not value or not isinstance(value, str):
        raise ValidationError('Nome é obrigatório')
    return require_utf8(value, 'Nome inválido')


def validate_email(value):
    if not isinstance(value, str) or not EMAIL_PATTERN.fullmatch(value):
        raise ValidationError('Email inválido')
    return value


def validate_password(value):
    if not isinstance(value, str) or len(value) < MIN_PASSWORD_LENGTH:
        raise ValidationError(f'Senha deve ter no mínimo {MIN_PASSWORD_LENGTH} caracteres')
    return require_utf8(value, 'Senha inválida')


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
