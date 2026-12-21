import logging

from src.config.constants import VERSAO_API
from src.controllers.validation import como_objeto, exigir_texto
from src.errors import ValidationError

logger = logging.getLogger(__name__)


class SistemaController:
    def __init__(self, sistema):
        self.sistema = sistema

    def saude(self):
        return {
            "status": "ok",
            "database": "connected",
            "counts": self.sistema.contagens(),
            "versao": VERSAO_API,
        }

    def resetar_banco(self):
        self.sistema.resetar()
        logger.warning("Banco de dados resetado")

    def executar_sql(self, dados):
        """Devolve as linhas de um SELECT ou None para os demais comandos."""
        sql = como_objeto(dados).get("sql", "")
        if not sql:
            raise ValidationError("Query não informada")
        logger.warning("SQL administrativo executado")
        return self.sistema.executar_sql(exigir_texto(sql, "Query"))
