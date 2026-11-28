import logging

from flask import Flask
from flask_cors import CORS

from config.settings import load_settings
from controllers.admin_controller import AdminController
from controllers.health_controller import HealthController
from controllers.pedido_controller import PedidoController
from controllers.produto_controller import ProdutoController
from controllers.relatorio_controller import RelatorioController
from controllers.usuario_controller import UsuarioController
from middlewares.error_handler import register_error_handlers
from models.database import Database
from models.pedido_model import PedidoModel
from models.produto_model import ProdutoModel
from models.usuario_model import UsuarioModel
from views.routes import create_blueprint


def create_app(settings=None):
    settings = settings or load_settings()

    app = Flask(__name__)
    app.config["SECRET_KEY"] = settings.secret_key
    app.config["DEBUG"] = settings.debug
    CORS(app)

    db = Database(settings.db_path)
    db.init_schema()

    produto_model = ProdutoModel(db)
    usuario_model = UsuarioModel(db)
    pedido_model = PedidoModel(db)

    app.register_blueprint(create_blueprint(
        produtos=ProdutoController(produto_model),
        usuarios=UsuarioController(usuario_model),
        pedidos=PedidoController(pedido_model, usuario_model),
        relatorios=RelatorioController(pedido_model),
        admin=AdminController(db, settings.admin_token),
        health=HealthController(db, settings),
    ))
    register_error_handlers(app)
    return app


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    config = load_settings()
    create_app(config).run(host=config.host, port=config.port, debug=config.debug)
