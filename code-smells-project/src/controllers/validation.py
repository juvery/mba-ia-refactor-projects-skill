"""Validadores de entrada compartilhados pelos controllers."""
import math
import re

from src.config.constants import INTEIRO_MAX
from src.errors import ValidationError

_FORMATO_EMAIL = re.compile(r"[^@\s]+@[^@\s]+\.[^@\s]+")


def exigir_objeto(dados):
    if not dados or not isinstance(dados, dict):
        raise ValidationError("Dados inválidos")
    return dados


def como_objeto(dados):
    """Trata corpo ausente ou que não é objeto como vazio; os campos obrigatórios acusam o erro."""
    return dados if isinstance(dados, dict) else {}


def exigir_texto(valor, rotulo):
    if not isinstance(valor, str):
        raise ValidationError(f"{rotulo} deve ser texto")
    try:
        valor.encode("utf-8")  # surrogate isolado (\ud800) não pode ser gravado nem passar pelo hash
    except UnicodeEncodeError:
        raise ValidationError(f"{rotulo} inválido") from None
    return valor


def exigir_inteiro(valor, rotulo):
    if isinstance(valor, bool) or not isinstance(valor, int) or abs(valor) > INTEIRO_MAX:
        raise ValidationError(f"{rotulo} deve ser um número inteiro")
    return valor


def exigir_numero(valor, rotulo):
    if isinstance(valor, bool) or not isinstance(valor, (int, float)):
        raise ValidationError(f"{rotulo} deve ser numérico")
    if abs(valor) > INTEIRO_MAX or not math.isfinite(valor):
        raise ValidationError(f"{rotulo} fora da faixa permitida")
    return valor


def numero_da_consulta(texto, rotulo):
    """Converte parâmetro de URL opcional em número; vazio vira None."""
    if not texto:
        return None
    try:
        valor = float(texto)
    except ValueError:
        raise ValidationError(f"{rotulo} deve ser numérico") from None
    return exigir_numero(valor, rotulo)


def exigir_email(valor):
    if not _FORMATO_EMAIL.fullmatch(exigir_texto(valor, "Email")):
        raise ValidationError("Email inválido")
    return valor
