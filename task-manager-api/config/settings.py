"""Configuração da aplicação, lida de variáveis de ambiente (ver .env.example)."""
import logging
import os
import secrets
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv

logger = logging.getLogger(__name__)

ENV_FILE = Path(__file__).resolve().parent.parent / '.env'
TRUE_VALUES = ('1', 'true', 'yes', 'on')


@dataclass(frozen=True)
class Settings:
    secret_key: str = field(repr=False)
    database_url: str = 'sqlite:///tasks.db'
    host: str = '127.0.0.1'
    port: int = 5000
    debug: bool = False
    cors_origins: tuple = ()
    admin_token: str | None = field(default=None, repr=False)
    log_level: str = 'INFO'

    @classmethod
    def from_env(cls):
        load_dotenv(ENV_FILE)  # não sobrescreve variáveis já definidas
        env = os.environ
        secret_key = env.get('SECRET_KEY')
        if not secret_key:
            logger.warning('SECRET_KEY não definida; usando chave aleatória desta execução')
            secret_key = secrets.token_hex(32)
        admin_token = env.get('ADMIN_TOKEN') or None
        if not admin_token:
            logger.warning('ADMIN_TOKEN não definido; operações administrativas responderão 401')
        origins = (origin.strip() for origin in env.get('CORS_ORIGINS', '').split(','))
        return cls(
            secret_key=secret_key,
            database_url=env.get('DATABASE_URL') or cls.database_url,
            host=env.get('HOST') or cls.host,
            port=int(env.get('PORT') or cls.port),
            debug=env.get('DEBUG', '').strip().lower() in TRUE_VALUES,
            cors_origins=tuple(origin for origin in origins if origin),
            admin_token=admin_token,
            log_level=(env.get('LOG_LEVEL') or cls.log_level).upper(),
        )
