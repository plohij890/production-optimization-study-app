from flask import request, jsonify, redirect, url_for
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
from flask_login import LoginManager

db = SQLAlchemy()
migrate = Migrate()
login_manager = LoginManager()

login_manager.login_view = 'auth.login'
login_manager.login_message = 'Для доступа необходимо войти в систему'
login_manager.login_message_category = 'info'

@login_manager.user_loader
def load_user(user_id):
    from models import User
    return User.query.get(int(user_id))

@login_manager.unauthorized_handler
def unauthorized():
    # Если путь начинается с /api, возвращаем JSON 401
    if request.path.startswith('/api/'):
        return jsonify({"error": "Для доступа необходимо войти в систему"}), 401
    return redirect(url_for('auth.login', next=request.path))
