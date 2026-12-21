import logging

from src.config.constants import (
    CATEGORIA_PADRAO,
    CATEGORIAS_VALIDAS,
    NOME_PRODUTO_MAX,
    NOME_PRODUTO_MIN,
)
from src.controllers.validation import (
    exigir_inteiro,
    exigir_numero,
    exigir_objeto,
    exigir_texto,
    numero_da_consulta,
)
from src.errors import NotFoundError, ValidationError

logger = logging.getLogger(__name__)

NAO_ENCONTRADO = "Produto não encontrado"


def _validar_produto(dados):
    exigir_objeto(dados)
    for campo, rotulo in (("nome", "Nome"), ("preco", "Preço"), ("estoque", "Estoque")):
        if campo not in dados:
            raise ValidationError(f"{rotulo} é obrigatório")

    produto = {
        "nome": exigir_texto(dados["nome"], "Nome"),
        "descricao": exigir_texto(dados.get("descricao", ""), "Descrição"),
        "preco": exigir_numero(dados["preco"], "Preço"),
        "estoque": exigir_inteiro(dados["estoque"], "Estoque"),
        "categoria": dados.get("categoria", CATEGORIA_PADRAO),
    }
    if produto["preco"] < 0:
        raise ValidationError("Preço não pode ser negativo")
    if produto["estoque"] < 0:
        raise ValidationError("Estoque não pode ser negativo")
    if len(produto["nome"]) < NOME_PRODUTO_MIN:
        raise ValidationError("Nome muito curto")
    if len(produto["nome"]) > NOME_PRODUTO_MAX:
        raise ValidationError("Nome muito longo")
    if produto["categoria"] not in CATEGORIAS_VALIDAS:
        raise ValidationError(f"Categoria inválida. Válidas: {list(CATEGORIAS_VALIDAS)}")
    return produto


class ProdutoController:
    def __init__(self, produtos):
        self.produtos = produtos

    def listar(self):
        return self.produtos.listar()

    def buscar_por_id(self, produto_id):
        produto = self.produtos.buscar_por_id(produto_id)
        if produto is None:
            raise NotFoundError(NAO_ENCONTRADO)
        return produto

    def buscar(self, termo, categoria, preco_min, preco_max):
        return self.produtos.buscar(
            termo,
            categoria,
            numero_da_consulta(preco_min, "preco_min"),
            numero_da_consulta(preco_max, "preco_max"),
        )

    def criar(self, dados):
        produto_id = self.produtos.criar(_validar_produto(dados))
        logger.info("Produto criado: id=%s", produto_id)
        return produto_id

    def atualizar(self, produto_id, dados):
        self.buscar_por_id(produto_id)  # 404 tem precedência sobre erro de validação
        if not self.produtos.atualizar(produto_id, _validar_produto(dados)):
            raise NotFoundError(NAO_ENCONTRADO)

    def deletar(self, produto_id):
        self.buscar_por_id(produto_id)
        if not self.produtos.deletar(produto_id):
            raise NotFoundError(NAO_ENCONTRADO)
        logger.info("Produto deletado: id=%s", produto_id)
