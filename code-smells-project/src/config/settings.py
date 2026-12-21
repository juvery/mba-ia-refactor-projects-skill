"""Configuração lida de variáveis de ambiente, com padrões seguros."""
import logging
import os
import secrets

logger = logging.getLogger(__name__)


def _bool(valor, padrao=False):
    if valor is None:
        return padrao
    return valor.strip().lower() in ("1", "true", "yes", "on")


class Settings:
    def __init__(self, env=os.environ):
        self.LOG_LEVEL = env.get("LOG_LEVEL", "INFO").upper()
        self.DEBUG = _bool(env.get("DEBUG"))
        self.HOST = env.get("HOST", "127.0.0.1")
        self.PORT = int(env.get("PORT", "5000"))
        self.DATABASE_PATH = env.get("DATABASE_PATH", "loja.db")
        self.SECRET_KEY = env.get("SECRET_KEY") or secrets.token_hex(32)
        self.secret_key_gerada = not env.get("SECRET_KEY")
        # Sem ADMIN_TOKEN, as rotas administrativas respondem 401 para todos.
        self.ADMIN_TOKEN = env.get("ADMIN_TOKEN")
        # Lista separada por vírgula; vazia mantém o CORS desligado.
        self.CORS_ORIGINS = [o.strip() for o in env.get("CORS_ORIGINS", "").split(",") if o.strip()]

    def registrar_avisos(self):
        if self.secret_key_gerada:
            logger.warning("SECRET_KEY não definida; usando chave aleatória desta execução")
        if not self.ADMIN_TOKEN:
            logger.warning("ADMIN_TOKEN não definido; rotas administrativas responderão 401")
