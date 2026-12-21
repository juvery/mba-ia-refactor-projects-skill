from flask import Blueprint, jsonify, request

from src.config.constants import VERSAO_API
from src.middlewares.admin_auth import require_admin


def criar_blueprint(controller):
    bp = Blueprint("sistema", __name__)

    @bp.get("/")
    def index():
        return jsonify({
            "mensagem": "Bem-vindo à API da Loja",
            "versao": VERSAO_API,
            "endpoints": {
                "produtos": "/produtos",
                "usuarios": "/usuarios",
                "pedidos": "/pedidos",
                "login": "/login",
                "relatorios": "/relatorios/vendas",
                "health": "/health",
            },
        })

    @bp.get("/health")
    def health_check():
        return jsonify(controller.saude())

    @bp.post("/admin/reset-db")
    @require_admin
    def resetar_banco():
        controller.resetar_banco()
        return jsonify({"mensagem": "Banco de dados resetado", "sucesso": True})

    @bp.post("/admin/query")
    @require_admin
    def executar_query():
        linhas = controller.executar_sql(request.get_json(silent=True))
        if linhas is None:
            return jsonify({"mensagem": "Query executada", "sucesso": True})
        return jsonify({"dados": linhas, "sucesso": True})

    return bp
