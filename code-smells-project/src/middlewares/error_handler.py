"""Converte exceções no formato único de erro da API."""
import logging

from flask import jsonify
from werkzeug.exceptions import HTTPException

from src.errors import AppError

logger = logging.getLogger(__name__)

MENSAGENS_HTTP = {404: "Rota não encontrada", 405: "Método não permitido"}


def _corpo(mensagem):
    return {"erro": mensagem, "sucesso": False}


def register_error_handlers(app):
    @app.errorhandler(AppError)
    def _erro_de_dominio(erro):
        return jsonify(_corpo(erro.mensagem)), erro.status

    @app.errorhandler(HTTPException)
    def _erro_http(erro):
        # Parte da resposta original para manter cabeçalhos como o Allow do 405.
        resposta = erro.get_response()
        resposta.data = jsonify(_corpo(MENSAGENS_HTTP.get(erro.code, erro.description))).data
        resposta.content_type = "application/json"
        return resposta

    @app.errorhandler(Exception)
    def _erro_inesperado(_erro):
        logger.exception("Erro inesperado")
        return jsonify(_corpo("Erro interno")), 500
