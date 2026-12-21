"""Ponto de integração para e-mail, SMS e push. Nenhum canal está configurado: só registra no log."""
import logging

logger = logging.getLogger(__name__)


class NotificacaoService:
    def pedido_criado(self, pedido_id, usuario_id):
        self._registrar("pedido criado", pedido_id, usuario_id)

    def pedido_aprovado(self, pedido_id):
        self._registrar("pedido aprovado", pedido_id)

    def pedido_cancelado(self, pedido_id):
        self._registrar("pedido cancelado", pedido_id)

    def _registrar(self, evento, pedido_id, usuario_id=None):
        logger.info(
            "Notificação não enviada (nenhum canal configurado): %s, pedido_id=%s usuario_id=%s",
            evento, pedido_id, usuario_id,
        )
