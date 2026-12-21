"""Hash e verificação de senha."""
import hmac

from werkzeug.security import check_password_hash, generate_password_hash

_PREFIXOS_HASH = ("scrypt:", "pbkdf2:")


def gerar_hash(senha):
    return generate_password_hash(senha)


def senha_em_texto_puro(armazenada):
    """Indica uma senha gravada antes da adoção do hash."""
    return not armazenada.startswith(_PREFIXOS_HASH)


def conferir_senha(armazenada, senha):
    if not armazenada:
        return False
    if senha_em_texto_puro(armazenada):
        return hmac.compare_digest(armazenada.encode(), senha.encode())
    return check_password_hash(armazenada, senha)
