"""Точка входа Flask-приложения."""

import os

from flask import Flask, jsonify

from config import Config
from extensions import db, login_manager, migrate
from models import Run, User
from routes.api import api_bp
from routes.auth import auth_bp
from routes.main import main_bp


class ApplicationFactory:
    """Собирает и настраивает экземпляр Flask-приложения."""

    def __init__(self, config_object=None):
        self.config_object = config_object or Config

    def create(self):
        """Создаёт приложение, подключает расширения и маршруты."""
        app = Flask(__name__)
        app.config.from_object(self.config_object)

        self._init_directories(app)
        self._init_extensions(app)
        self._register_blueprints(app)
        self._register_shell_context(app)
        self._register_healthcheck(app)
        return app

    @staticmethod
    def _init_directories(app):
        """Создаёт каталог instance для файла базы данных."""
        os.makedirs(app.instance_path, exist_ok=True)

    @staticmethod
    def _init_extensions(app):
        """Подключает базу данных, миграции и авторизацию."""
        db.init_app(app)
        migrate.init_app(app, db)
        login_manager.init_app(app)

    @staticmethod
    def _register_blueprints(app):
        """Регистрирует наборы маршрутов приложения."""
        app.register_blueprint(auth_bp)
        app.register_blueprint(api_bp)
        app.register_blueprint(main_bp)

    @staticmethod
    def _register_shell_context(app):
        """Добавляет модели в контекст flask shell."""
        @app.shell_context_processor
        def make_shell_context():
            """Отдаёт модели и объект базы в контекст flask shell."""
            return {'db': db, 'User': User, 'Run': Run}

    @staticmethod
    def _register_healthcheck(app):
        """Добавляет проверку доступности приложения."""
        @app.route('/health', methods=['GET'])
        def health():
            """Проверяет, что приложение запущено."""
            return jsonify({"status": "ok"}), 200


def create_app(config_object=None):
    """Создаёт и настраивает экземпляр приложения."""
    return ApplicationFactory(config_object).create()


if __name__ == '__main__':
    application = create_app()
    application.run(debug=True)
