"""Точка входа Flask-приложения."""

import os

from flask import Flask, jsonify

from config import Config
from extensions import db, login_manager, migrate
from models import Run, User
from routes.api import api_bp
from routes.auth import auth_bp
from routes.main import main_bp


def create_app(config_object=None):
    """Создаёт и настраивает экземпляр приложения."""
    app = Flask(__name__)
    app.config.from_object(config_object or Config)

    os.makedirs(app.instance_path, exist_ok=True)
    db.init_app(app)
    migrate.init_app(app, db)
    login_manager.init_app(app)

    app.register_blueprint(auth_bp)
    app.register_blueprint(api_bp)
    app.register_blueprint(main_bp)

    @app.shell_context_processor
    def make_shell_context():
        """Отдаёт модели и объект базы в контекст flask shell."""
        return {'db': db, 'User': User, 'Run': Run}

    @app.route('/health', methods=['GET'])
    def health():
        """Проверяет, что приложение запущено."""
        return jsonify({"status": "ok"}), 200

    return app


if __name__ == '__main__':
    application = create_app()
    application.run(debug=True)
