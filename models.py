"""Модели базы данных: пользователи, запуски решателя и результаты анализа."""

import json
from datetime import datetime, timezone

from flask_login import UserMixin
from werkzeug.security import check_password_hash, generate_password_hash

from extensions import db
from solver.domain.result import OptimizationResult
from solver.domain.task import OptimizationTask


class User(db.Model, UserMixin):
    """Пользователь приложения."""

    __tablename__ = 'user'

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(64), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(256), nullable=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    runs = db.relationship('Run', backref='user', cascade='all, delete-orphan')

    @classmethod
    def create(cls, username, password):
        """Создаёт пользователя с захешированным паролем."""
        user = cls(username=username)
        user.set_password(password)
        return user

    @classmethod
    def authenticate(cls, username, password):
        """Возвращает пользователя, если логин и пароль верны, иначе None."""
        user = cls.query.filter_by(username=username).first()
        if user and user.check_password(password):
            return user
        return None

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

    @classmethod
    def from_result(cls, user_id, method, task, result, params):
        """Создаёт запись запуска по задаче и результату расчёта."""
        run = cls(
            user_id=user_id,
            method=method,
            result_x1=result.x1,
            result_x2=result.x2,
            result_F=result.best_value,
            evaluations=result.evaluations,
            time_ms=result.time_ms,
            iterations=result.iterations,
            feasible_count=result.feasible_count,
            total_count=result.total_count,
        )
        run.set_coeffs(task.to_dict())
        run.set_params(params)
        run.set_trace(result.trace)
        return run

    def to_task(self):
        """Возвращает задачу, восстановленную из сохранённых коэффициентов."""
        return OptimizationTask.from_raw(self.get_coeffs())

    def to_result(self):
        """Возвращает результат запуска как доменный объект."""
        return OptimizationResult(
            best_point=[self.result_x1, self.result_x2],
            best_value=self.result_F,
            evaluations=self.evaluations,
            time_ms=self.time_ms,
            iterations=self.iterations,
            feasible_count=self.feasible_count,
            total_count=self.total_count,
            trace=self.get_trace(),
        )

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

    @classmethod
    def from_analysis(cls, user_id, base_run_id, delta_equip, delta_income,
                      method, result):
        """Создаёт запись результата анализа чувствительности."""
        return cls(
            user_id=user_id,
            base_run_id=base_run_id,
            delta_equip=delta_equip,
            delta_income=delta_income,
            new_method=method,
            new_result_x1=result.x1,
            new_result_x2=result.x2,
            new_result_F=result.best_value,
        )

    def __repr__(self):
        return f'<SensitivityResult {self.id} F={self.new_result_F}>'
