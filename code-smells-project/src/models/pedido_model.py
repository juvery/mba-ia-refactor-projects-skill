from src.config.constants import (
    PRODUTO_DESCONHECIDO,
    STATUS_APROVADO,
    STATUS_CANCELADO,
    STATUS_PENDENTE,
)
from src.errors import NotFoundError, ValidationError
from src.models.database import cabe_no_banco, transacao

_CONSULTA_PEDIDOS = """
    SELECT p.id, p.usuario_id, p.status, p.total, p.criado_em,
           i.id AS item_id, i.produto_id, i.quantidade, i.preco_unitario,
           pr.id AS produto_encontrado, pr.nome AS produto_nome
    FROM pedidos p
    LEFT JOIN itens_pedido i ON i.pedido_id = p.id
    LEFT JOIN produtos pr ON pr.id = i.produto_id
"""
_ORDEM_PEDIDOS = " ORDER BY p.id, i.id"


def _agrupar_pedidos(linhas):
    pedidos = {}
    for linha in linhas:
        pedido = pedidos.setdefault(linha["id"], {
            "id": linha["id"],
            "usuario_id": linha["usuario_id"],
            "status": linha["status"],
            "total": linha["total"],
            "criado_em": linha["criado_em"],
            "itens": [],
        })
        if linha["item_id"] is not None:
            encontrado = linha["produto_encontrado"] is not None
            pedido["itens"].append({
                "produto_id": linha["produto_id"],
                "produto_nome": linha["produto_nome"] if encontrado else PRODUTO_DESCONHECIDO,
                "quantidade": linha["quantidade"],
                "preco_unitario": linha["preco_unitario"],
            })
    return list(pedidos.values())


def _baixar_estoque(db, produto_id, quantidade):
    """Baixa condicional: devolve False, sem alterar nada, se não houver saldo."""
    cursor = db.execute(
        "UPDATE produtos SET estoque = estoque - ? WHERE id = ? AND estoque >= ?",
        (quantidade, produto_id, quantidade),
    )
    return cursor.rowcount > 0


class PedidoModel:
    def __init__(self, get_db):
        self.get_db = get_db

    def listar(self):
        return _agrupar_pedidos(self.get_db().execute(_CONSULTA_PEDIDOS + _ORDEM_PEDIDOS))

    def listar_por_usuario(self, usuario_id):
        if not cabe_no_banco(usuario_id):
            return []
        return _agrupar_pedidos(self.get_db().execute(
            _CONSULTA_PEDIDOS + " WHERE p.usuario_id = ?" + _ORDEM_PEDIDOS, (usuario_id,)
        ))

    def criar(self, usuario_id, itens):
        """Baixa o estoque e grava pedido e itens numa transação só."""
        quantidades = {}
        for item in itens:
            produto_id = item["produto_id"]
            quantidades[produto_id] = quantidades.get(produto_id, 0) + item["quantidade"]

        with transacao(self.get_db()) as db:
            if not db.execute("SELECT 1 FROM usuarios WHERE id = ?", (usuario_id,)).fetchone():
                raise ValidationError("Usuário não encontrado")

            marcadores = ", ".join("?" * len(quantidades))  # só placeholders
            produtos = {linha["id"]: linha for linha in db.execute(
                f"SELECT id, nome, preco, estoque FROM produtos WHERE id IN ({marcadores})",
                list(quantidades),
            )}
            for produto_id, quantidade in quantidades.items():
                produto = produtos.get(produto_id)
                if produto is None:
                    raise ValidationError(f"Produto {produto_id} não encontrado")
                # A comparação em Python evita levar ao SQLite uma soma maior que o INTEGER dele.
                if produto["estoque"] < quantidade or not _baixar_estoque(db, produto_id, quantidade):
                    raise ValidationError(f"Estoque insuficiente para {produto['nome']}")

            total = sum(produtos[item["produto_id"]]["preco"] * item["quantidade"] for item in itens)
            pedido_id = db.execute(
                "INSERT INTO pedidos (usuario_id, status, total) VALUES (?, ?, ?)",
                # Sem o arredondamento, o ruído de ponto flutuante (3899.7000000000003) iria para o banco.
                (usuario_id, STATUS_PENDENTE, round(total, 6)),
            ).lastrowid
            db.executemany(
                "INSERT INTO itens_pedido (pedido_id, produto_id, quantidade, preco_unitario) "
                "VALUES (?, ?, ?, ?)",
                [(pedido_id, item["produto_id"], item["quantidade"], produtos[item["produto_id"]]["preco"])
                 for item in itens],
            )
        return {"pedido_id": pedido_id, "total": total}

    def atualizar_status(self, pedido_id, novo_status):
        """Entrar em 'cancelado' devolve o estoque uma vez; sair de 'cancelado' baixa de novo."""
        if not cabe_no_banco(pedido_id):
            raise NotFoundError("Pedido não encontrado")
        with transacao(self.get_db()) as db:
            pedido = db.execute("SELECT status FROM pedidos WHERE id = ?", (pedido_id,)).fetchone()
            if pedido is None:
                raise NotFoundError("Pedido não encontrado")

            estava_cancelado = pedido["status"] == STATUS_CANCELADO
            sera_cancelado = novo_status == STATUS_CANCELADO
            if estava_cancelado != sera_cancelado:
                itens = db.execute(
                    "SELECT produto_id, quantidade FROM itens_pedido WHERE pedido_id = ?", (pedido_id,)
                ).fetchall()
                if sera_cancelado:
                    db.executemany(
                        "UPDATE produtos SET estoque = estoque + ? WHERE id = ?",
                        [(item["quantidade"], item["produto_id"]) for item in itens],
                    )
                elif not all(_baixar_estoque(db, item["produto_id"], item["quantidade"]) for item in itens):
                    raise ValidationError("Estoque insuficiente para reativar o pedido")

            db.execute("UPDATE pedidos SET status = ? WHERE id = ?", (novo_status, pedido_id))

    def resumo_vendas(self):
        linha = self.get_db().execute(
            """
            SELECT COUNT(*) AS total_pedidos,
                   COALESCE(SUM(total), 0) AS faturamento,
                   COUNT(CASE WHEN status = ? THEN 1 END) AS pendentes,
                   COUNT(CASE WHEN status = ? THEN 1 END) AS aprovados,
                   COUNT(CASE WHEN status = ? THEN 1 END) AS cancelados
            FROM pedidos
            """,
            (STATUS_PENDENTE, STATUS_APROVADO, STATUS_CANCELADO),
        ).fetchone()
        return dict(linha)
