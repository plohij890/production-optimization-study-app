"""Модели базы данных: пользователи, запуски решателя и результаты анализа."""

import json
from datetime import datetime, timezone

from flask_login import UserMixin
from werkzeug.security import check_password_hash, generate_password_hash

from extensions import db


class User(db.Model, UserMixin):
    """Пользователь приложения."""

    __tablename__ = 'user'

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(64), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(256), nullable=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    runs = db.relationship('Run', backref='user', cascade='all, delete-orphan')

    def set_password(self, password):
        """Сохраняет хеш пароля."""
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        """Проверяет пароль по сохранённому хешу."""
        return check_password_hash(self.password_hash, password)

    def __repr__(self):
        return f'<User {self.username}>'


class Run(db.Model):
    """Сохранённый запуск решателя вместе с параметрами и трассировкой."""

    __tablename__ = 'run'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False, index=True)
    method = db.Column(db.String(16), nullable=False)

    coeffs_json = db.Column(db.Text, nullable=False)
    method_params_json = db.Column(db.Text, nullable=False)
    trace_json = db.Column(db.Text, nullable=False)

    result_x1 = db.Column(db.Float)
    result_x2 = db.Column(db.Float)
    result_F = db.Column(db.Float)
    evaluations = db.Column(db.Integer)
    time_ms = db.Column(db.Float)
    iterations = db.Column(db.Integer)
    feasible_count = db.Column(db.Integer)
    total_count = db.Column(db.Integer)

    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), index=True)

    def set_coeffs(self, data):
        """Сохраняет коэффициенты задачи в JSON."""
        self.coeffs_json = json.dumps(data)

    def get_coeffs(self):
        """Возвращает коэффициенты задачи из JSON."""
        return json.loads(self.coeffs_json)

    def set_params(self, data):
        """Сохраняет параметры метода в JSON."""
        self.method_params_json = json.dumps(data)

    def get_params(self):
        """Возвращает параметры метода из JSON."""
        return json.loads(self.method_params_json)

    def set_trace(self, data):
        """Сохраняет трассировку вычислений в JSON."""
        self.trace_json = json.dumps(data)

    def get_trace(self):
        """Возвращает трассировку вычислений из JSON."""
        return json.loads(self.trace_json)

    def __repr__(self):
        return f'<Run {self.id} {self.method} {self.result_F}>'


class SensitivityResult(db.Model):
    """Результат пересчёта задачи при изменении ресурса или дохода."""

    __tablename__ = 'sensitivity_result'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    base_run_id = db.Column(db.Integer, db.ForeignKey('run.id'), nullable=True)
    delta_equip = db.Column(db.Float, default=0.0)
    delta_income = db.Column(db.Float, default=0.0)
    new_method = db.Column(db.String(16))
    new_result_x1 = db.Column(db.Float)
    new_result_x2 = db.Column(db.Float)
    new_result_F = db.Column(db.Float)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), index=True)

    user = db.relationship('User', backref='sensitivity_results')

    def __repr__(self):
        return f'<SensitivityResult {self.id} F={self.new_result_F}>'
