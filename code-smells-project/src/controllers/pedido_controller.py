import logging

from src.config.constants import STATUS_APROVADO, STATUS_CANCELADO, STATUS_PEDIDO_VALIDOS
from src.controllers.validation import como_objeto, exigir_inteiro, exigir_objeto
from src.errors import ValidationError

logger = logging.getLogger(__name__)


def _validar_itens(itens):
    if not itens or not isinstance(itens, list):
        raise ValidationError("Pedido deve ter pelo menos 1 item")
    validados = []
    for item in itens:
        exigir_objeto(item)
        produto_id = exigir_inteiro(item.get("produto_id"), "produto_id")
        quantidade = exigir_inteiro(item.get("quantidade"), "Quantidade")
        if quantidade < 1:
            raise ValidationError("Quantidade deve ser maior que zero")
        validados.append({"produto_id": produto_id, "quantidade": quantidade})
    return validados


class PedidoController:
    def __init__(self, pedidos, notificacoes):
        self.pedidos = pedidos
        self.notificacoes = notificacoes

    def listar(self):
        return self.pedidos.listar()

    def listar_por_usuario(self, usuario_id):
        return self.pedidos.listar_por_usuario(usuario_id)

    def criar(self, dados):
        exigir_objeto(dados)
        usuario_id = dados.get("usuario_id")
        if not usuario_id:
            raise ValidationError("Usuario ID é obrigatório")
        itens = _validar_itens(dados.get("itens"))
        exigir_inteiro(usuario_id, "Usuario ID")

        resultado = self.pedidos.criar(usuario_id, itens)
        logger.info("Pedido criado: id=%s usuario_id=%s", resultado["pedido_id"], usuario_id)
        self.notificacoes.pedido_criado(resultado["pedido_id"], usuario_id)
        return resultado

    def atualizar_status(self, pedido_id, dados):
        novo_status = como_objeto(dados).get("status", "")
        if novo_status not in STATUS_PEDIDO_VALIDOS:
            raise ValidationError("Status inválido")

        self.pedidos.atualizar_status(pedido_id, novo_status)
        logger.info("Status do pedido atualizado: id=%s status=%s", pedido_id, novo_status)
        if novo_status == STATUS_APROVADO:
            self.notificacoes.pedido_aprovado(pedido_id)
        elif novo_status == STATUS_CANCELADO:
            self.notificacoes.pedido_cancelado(pedido_id)
