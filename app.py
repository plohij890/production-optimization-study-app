from flask import Flask, jsonify, render_template
from config import Config
from extensions import db, migrate, login_manager
from models import User, Run
from routes.auth import auth_bp
from routes.api import api_bp
from routes.main import main_bp
import os

def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    os.makedirs(app.instance_path, exist_ok=True)
    db.init_app(app)
    migrate.init_app(app, db)
    login_manager.init_app(app)

    app.register_blueprint(auth_bp)
    app.register_blueprint(api_bp)
    app.register_blueprint(main_bp)

    @app.shell_context_processor
    def make_shell_context():
        return {'db': db, 'User': User, 'Run': Run}

    @app.route('/health', methods=['GET'])
    def health():
        return jsonify({"status": "ok"}), 200

    return app

if __name__ == '__main__':
    app = create_app()
    app.run(debug=True)
