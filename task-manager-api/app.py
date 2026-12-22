"""Ponto de entrada e composition root da API."""
import logging
from datetime import datetime

from flask import Flask
from flask_cors import CORS

from config.settings import Settings
from database import db
from middlewares.error_handler import register_error_handlers
from routes.category_routes import category_bp
from routes.report_routes import report_bp
from routes.task_routes import task_bp
from routes.user_routes import user_bp


def create_app(settings=None):
    logging.basicConfig(format='%(asctime)s %(levelname)s %(name)s %(message)s')
    settings = settings or Settings.from_env()
    logging.getLogger().setLevel(settings.log_level)

    app = Flask(__name__)
    app.config.update(
        SETTINGS=settings,
        SECRET_KEY=settings.secret_key,
        ADMIN_TOKEN=settings.admin_token,
        SQLALCHEMY_DATABASE_URI=settings.database_url,
        SQLALCHEMY_TRACK_MODIFICATIONS=False,
    )
    if settings.cors_origins:
        CORS(app, origins=list(settings.cors_origins))

    db.init_app(app)
    for blueprint in (task_bp, user_bp, category_bp, report_bp):
        app.register_blueprint(blueprint)
    register_error_handlers(app)

    @app.route('/health')
    def health():
        return {'status': 'ok', 'timestamp': str(datetime.now())}

    @app.route('/')
    def index():
        return {'message': 'Task Manager API', 'version': '1.0'}

    with app.app_context():
        db.create_all()
    return app


app = create_app()

if __name__ == '__main__':
    run_settings = app.config['SETTINGS']
    app.run(host=run_settings.host, port=run_settings.port, debug=run_settings.debug)
