"""Operações que valem para o banco inteiro: contagens, reset e SQL administrativo."""
import sqlite3

from src.errors import ValidationError
from src.models.database import transacao


class SistemaModel:
    def __init__(self, get_db):
        self.get_db = get_db

    def contagens(self):
        linha = self.get_db().execute(
            "SELECT (SELECT COUNT(*) FROM produtos) AS produtos, "
            "(SELECT COUNT(*) FROM usuarios) AS usuarios, "
            "(SELECT COUNT(*) FROM pedidos) AS pedidos"
        ).fetchone()
        return dict(linha)

    def resetar(self):
        with transacao(self.get_db()) as db:
            db.execute("DELETE FROM itens_pedido")
            db.execute("DELETE FROM pedidos")
            db.execute("DELETE FROM produtos")
            db.execute("DELETE FROM usuarios")

    def executar_sql(self, sql):
        """Executa SQL livre; a rota exige token de administrador. Só SELECT devolve linhas."""
        try:
            with self.get_db() as db:
                cursor = db.execute(sql)
                if sql.strip().upper().startswith("SELECT"):
                    return [dict(linha) for linha in cursor.fetchall()]
                return None
        except sqlite3.Error as erro:
            # O detalhe só chega a quem já tem acesso total ao banco.
            raise ValidationError(f"Erro ao executar a query: {erro}") from erro
