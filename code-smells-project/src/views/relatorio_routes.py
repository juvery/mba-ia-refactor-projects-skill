from flask import Blueprint, jsonify

from src.middlewares.admin_auth import require_admin


def criar_blueprint(controller):
    bp = Blueprint("relatorios", __name__)

    @bp.get("/relatorios/vendas")
    @require_admin
    def relatorio_vendas():
        return jsonify({"dados": controller.vendas(), "sucesso": True})

    return bp
