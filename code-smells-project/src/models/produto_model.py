from src.errors import ConflictError
from src.models.database import cabe_no_banco, transacao

CAMPOS = ("id", "nome", "descricao", "preco", "estoque", "categoria", "ativo", "criado_em")


def _para_dict(linha):
    return {campo: linha[campo] for campo in CAMPOS}


class ProdutoModel:
    def __init__(self, get_db):
        self.get_db = get_db

    def listar(self):
        linhas = self.get_db().execute("SELECT * FROM produtos ORDER BY id").fetchall()
        return [_para_dict(linha) for linha in linhas]

    def buscar_por_id(self, produto_id):
        if not cabe_no_banco(produto_id):
            return None
        linha = self.get_db().execute("SELECT * FROM produtos WHERE id = ?", (produto_id,)).fetchone()
        return _para_dict(linha) if linha else None

    def buscar(self, termo, categoria=None, preco_min=None, preco_max=None):
        clausulas, params = ["1=1"], []
        if termo:
            clausulas.append("(nome LIKE ? OR descricao LIKE ?)")
            params += [f"%{termo}%", f"%{termo}%"]
        if categoria:
            clausulas.append("categoria = ?")
            params.append(categoria)
        if preco_min:
            clausulas.append("preco >= ?")
            params.append(preco_min)
        if preco_max:
            clausulas.append("preco <= ?")
            params.append(preco_max)
        # A f-string só junta cláusulas fixas; os valores vão em params.
        linhas = self.get_db().execute(
            f"SELECT * FROM produtos WHERE {' AND '.join(clausulas)} ORDER BY id", params
        ).fetchall()
        return [_para_dict(linha) for linha in linhas]

    def criar(self, produto):
        with self.get_db() as db:
            cursor = db.execute(
                "INSERT INTO produtos (nome, descricao, preco, estoque, categoria) "
                "VALUES (:nome, :descricao, :preco, :estoque, :categoria)",
                produto,
            )
        return cursor.lastrowid

    def atualizar(self, produto_id, produto):
        """Devolve False se o produto não existe mais."""
        with self.get_db() as db:
            cursor = db.execute(
                "UPDATE produtos SET nome = :nome, descricao = :descricao, preco = :preco, "
                "estoque = :estoque, categoria = :categoria WHERE id = :id",
                {**produto, "id": produto_id},
            )
        return cursor.rowcount > 0

    def deletar(self, produto_id):
        """Devolve False se o produto não existe mais. Recusa produto que já está em pedidos."""
        with transacao(self.get_db()) as db:
            vendido = db.execute(
                "SELECT 1 FROM itens_pedido WHERE produto_id = ? LIMIT 1", (produto_id,)
            ).fetchone()
            if vendido:
                raise ConflictError("Produto possui pedidos e não pode ser deletado")
            cursor = db.execute("DELETE FROM produtos WHERE id = ?", (produto_id,))
        return cursor.rowcount > 0
