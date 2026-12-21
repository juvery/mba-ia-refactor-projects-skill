"""Composition root: monta configuração, banco, models, controllers e rotas."""
import logging

from flask import Flask
from flask_cors import CORS

from src.config.settings import Settings
from src.controllers.pedido_controller import PedidoController
from src.controllers.produto_controller import ProdutoController
from src.controllers.relatorio_controller import RelatorioController
from src.controllers.sistema_controller import SistemaController
from src.controllers.usuario_controller import UsuarioController
from src.middlewares.error_handler import register_error_handlers
from src.models import database
from src.models.pedido_model import PedidoModel
from src.models.produto_model import ProdutoModel
from src.models.sistema_model import SistemaModel
from src.models.usuario_model import UsuarioModel
from src.services.notificacao_service import NotificacaoService
from src.views import (
    pedido_routes,
    produto_routes,
    relatorio_routes,
    sistema_routes,
    usuario_routes,
)


def create_app(settings=None):
    settings = settings or Settings()
    logging.basicConfig(level=settings.LOG_LEVEL, format="%(asctime)s %(levelname)s %(name)s %(message)s")
    settings.registrar_avisos()

    app = Flask(__name__)
    app.config["SETTINGS"] = settings
    app.config["SECRET_KEY"] = settings.SECRET_KEY
    if settings.CORS_ORIGINS:
        CORS(app, origins=settings.CORS_ORIGINS)

    database.init_app(app)
    pedidos = PedidoModel(database.get_db)

    app.register_blueprint(produto_routes.criar_blueprint(ProdutoController(ProdutoModel(database.get_db))))
    app.register_blueprint(usuario_routes.criar_blueprint(UsuarioController(UsuarioModel(database.get_db))))
    app.register_blueprint(pedido_routes.criar_blueprint(PedidoController(pedidos, NotificacaoService())))
    app.register_blueprint(relatorio_routes.criar_blueprint(RelatorioController(pedidos)))
    app.register_blueprint(sistema_routes.criar_blueprint(SistemaController(SistemaModel(database.get_db))))
    register_error_handlers(app)
    return app
