"""Работа с историей запусков: сохранение, чтение и удаление.

Слой разделён на две роли: `RunRepository` знает, как обращаться к базе,
а `HistoryService` описывает сценарии использования истории запусков.
"""

from __future__ import annotations

from extensions import db
from models import Run, SensitivityResult


class RunRepository:
    """Хранилище запусков решателя и результатов анализа чувствительности."""

    def add(self, instance):
        """Добавляет объект в сессию базы данных."""
        db.session.add(instance)
        return instance

    def commit(self):
        """Фиксирует текущую транзакцию."""
        db.session.commit()

    def rollback(self):
        """Откатывает текущую транзакцию."""
        db.session.rollback()

    def get(self, run_id):
        """Возвращает запуск по идентификатору или None."""
        return db.session.get(Run, run_id)

    def get_or_404(self, run_id):
        """Возвращает запуск или прерывает запрос ошибкой 404."""
        return db.get_or_404(Run, run_id)

    def delete(self, instance):
        """Помечает объект на удаление."""
        db.session.delete(instance)

    def for_user(self, user_id):
        """Возвращает запрос запусков пользователя, новые — первыми."""
        return (Run.query
                .filter_by(user_id=user_id)
                .order_by(Run.created_at.desc()))

    def recent_sensitivity(self, user_id, limit=10):
        """Возвращает последние результаты анализа чувствительности."""
        return (SensitivityResult.query
                .filter_by(user_id=user_id)
                .order_by(SensitivityResult.created_at.desc())
                .limit(limit)
                .all())


class HistoryService:
    """Сценарии работы с историей расчётов пользователя."""

    DEFAULT_LIMIT = 5
    MAX_LIMIT = 100

    def __init__(self, repository=None):
        self.repository = repository or RunRepository()

    def record(self, user, method, task, result, params):
        """Добавляет запуск в историю без фиксации транзакции."""
        run = Run.from_result(user.id, method, task, result, params)
        return self.repository.add(run)

    def record_sensitivity(self, user, base_run_id, delta_equip,
                           delta_income, method, result):
        """Добавляет результат анализа чувствительности."""
        record = SensitivityResult.from_analysis(
            user.id, base_run_id, delta_equip, delta_income, method, result)
        return self.repository.add(record)

    def commit(self):
        """Фиксирует изменения, накопленные в транзакции."""
        self.repository.commit()

    def get_own(self, user, run_id):
        """Возвращает запуск пользователя либо None при отсутствии прав."""
        run = self.repository.get_or_404(run_id)
        if run.user_id != user.id:
            return None
        return run

    def paginate(self, user, offset=0, limit=DEFAULT_LIMIT):
        """Возвращает страницу истории запусков и признаки листания."""
        offset = max(0, int(offset))
        limit = max(1, min(int(limit), self.MAX_LIMIT))

        query = self.repository.for_user(user.id)
        total = query.count()
        runs = query.offset(offset).limit(limit).all()

        return {
            "runs": [{
                "id": run.id,
                "method": run.method,
                "result_x1": run.result_x1,
                "result_x2": run.result_x2,
                "result_F": run.result_F,
                "evaluations": run.evaluations,
                "time_ms": run.time_ms,
                "iterations": run.iterations,
                "created_at": run.created_at.isoformat(),
            } for run in runs],
            "has_more": offset + len(runs) < total,
            "total": total,
            "offset": offset,
            "limit": limit,
        }

    def delete(self, user, run_id):
        """Удаляет запуск пользователя; False означает запрет доступа."""
        run = self.get_own(user, run_id)
        if run is None:
            return False
        self.repository.delete(run)
        self.commit()
        return True

    def recent_sensitivity(self, user, limit=10):
        """Возвращает последние результаты анализа чувствительности."""
        results = self.repository.recent_sensitivity(user.id, limit)
        return [{
            "id": result.id,
            "delta_equip": result.delta_equip,
            "delta_income": result.delta_income,
            "new_method": result.new_method,
            "new_result_F": result.new_result_F,
            "created_at": result.created_at.isoformat(),
        } for result in results]
