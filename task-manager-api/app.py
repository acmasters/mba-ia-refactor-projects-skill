import logging

from flask import Flask
from flask_cors import CORS

from config.settings import load_settings
from controllers.category_controller import CategoryController
from controllers.report_controller import ReportController
from controllers.task_controller import TaskController
from controllers.user_controller import UserController
from database import db
from middlewares.auth import register_auth
from middlewares.error_handler import register_error_handlers
from repositories.category_repository import CategoryRepository
from repositories.task_repository import TaskRepository
from repositories.user_repository import UserRepository
from routes import category_routes, meta_routes, report_routes, task_routes, user_routes
from services.token_service import TokenService


def create_app(settings=None):
    settings = settings or load_settings()

    app = Flask(__name__)
    app.config['SQLALCHEMY_DATABASE_URI'] = settings.database_uri
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    app.config['SECRET_KEY'] = settings.secret_key
    app.config['DEBUG'] = settings.debug

    CORS(app)
    db.init_app(app)
    import models  # noqa: F401  (registra os modelos antes do create_all)
    with app.app_context():
        db.create_all()

    users = UserRepository()
    tasks = TaskRepository()
    categories = CategoryRepository()
    tokens = TokenService(settings.secret_key, settings.token_max_age)

    app.register_blueprint(meta_routes.create_blueprint())
    app.register_blueprint(task_routes.create_blueprint(TaskController(tasks, users, categories)))
    app.register_blueprint(user_routes.create_blueprint(UserController(users, tasks, tokens)))
    app.register_blueprint(report_routes.create_blueprint(ReportController(tasks, users, categories)))
    app.register_blueprint(category_routes.create_blueprint(CategoryController(categories)))

    register_auth(app, tokens, users)
    register_error_handlers(app)
    return app


if __name__ == '__main__':
    logging.basicConfig(level=logging.INFO)
    config = load_settings()
    create_app(config).run(host=config.host, port=config.port, debug=config.debug)
