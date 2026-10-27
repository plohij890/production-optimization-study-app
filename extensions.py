"""Расширения Flask и обработчики авторизации."""

from flask import jsonify, redirect, request, url_for
from flask_login import LoginManager
from flask_migrate import Migrate
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()
migrate = Migrate()
login_manager = LoginManager()

login_manager.login_view = 'auth.login'
login_manager.login_message = 'Для доступа необходимо войти в систему'
login_manager.login_message_category = 'info'


@login_manager.user_loader
def load_user(user_id):
    """Загружает пользователя по идентификатору из сессии."""
    from models import User
    return db.session.get(User, int(user_id))


@login_manager.unauthorized_handler
def unauthorized():
    """Отдаёт 401 для API и перенаправляет на вход для страниц."""
    if request.path.startswith('/api/'):
        return jsonify({"error": "Для доступа необходимо войти в систему"}), 401
    return redirect(url_for('auth.login', next=request.path))
