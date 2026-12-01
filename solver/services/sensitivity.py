"""Сервис анализа чувствительности.

Пересчитывает задачу при изменении расхода ресурса и дохода, считает
прирост, теневую цену ресурса и срок окупаемости модернизации.
"""

from __future__ import annotations

from solver.domain.task import OptimizationTask
from solver.services.history import HistoryService
from solver.services.optimization import OptimizationService
from solver.sensitivity import compute_shadow_price, payback_days


class SensitivityService:
    """Сценарии «что будет, если» для уже решённой задачи."""

    def __init__(self, optimizer=None, history=None):
        self.optimizer = optimizer or OptimizationService()
        self.history = history or HistoryService()

    def base_from_run(self, user, run_id):
        """Возвращает задачу и результат сохранённого запуска пользователя."""
        run = self.history.get_own(user, run_id)
        if run is None:
            return None, None
        return run.to_task(), run.to_result()

    def analyze(self, user, method, data, delta_equip, delta_income):
        """Считает базовый и изменённый сценарии и возвращает ответ API.

        Возвращает None, если запрошенный запуск принадлежит другому
        пользователю (маршрут отвечает 403).
        """
        data = data or {}
        base_run_id = data.get('base_run_id')

        if base_run_id:
            try:
                base_run_id = int(base_run_id)
            except (TypeError, ValueError):
                raise ValueError("base_run_id должен быть целым числом") from None
            task, base_result = self.base_from_run(user, base_run_id)
            if base_result is None:
                return None
        else:
            if data.get('coeffs') is None:
                raise ValueError(
                    "Передайте коэффициенты задачи (coeffs) "
                    "или сохранённый запуск (base_run_id)")
            task = OptimizationTask.from_raw(data['coeffs'])
            base_result, _ = self.optimizer.run(method, task, data)

        new_task = (task
                    .with_equipment_delta(delta_equip)
                    .with_income_delta(delta_income))
        new_result, _ = self.optimizer.run(method, new_task, data)

        self.history.record_sensitivity(
            user, base_run_id, delta_equip, delta_income, method, new_result)
        self.history.commit()

        return self.payload(task, base_result, new_task, new_result,
                            delta_equip, data.get('modernization_cost'))

    @staticmethod
    def payload(task, base_result, new_task, new_result, delta_equip,
                modernization_cost=None):
        """Формирует тело ответа анализа чувствительности."""
        base_value = base_result.best_value
        sense = task.sense
        raw_change = new_result.best_value - base_value
        additional_income = sense * raw_change
        base_capacity = task.constraints[0].b

        return {
            "base": {
                "x1": base_result.x1,
                "x2": base_result.x2,
                "F": base_value,
                "coeffs": task.to_dict(),
            },
            "modified": {
                "x1": new_result.x1,
                "x2": new_result.x2,
                "F": new_result.best_value,
                "coeffs": new_task.to_dict(),
            },
            "deltas": {
                "delta_x1": new_result.x1 - base_result.x1,
                "delta_x2": new_result.x2 - base_result.x2,
                "delta_F_abs": raw_change,
                "delta_F_percent": (raw_change / abs(base_value) * 100) if base_value else 0,
            },
            "objective": 'min' if sense < 0 else 'max',
            "shadow_price_capacity": sense * compute_shadow_price(
                base_value, new_result.best_value, delta_equip, base_capacity),
            "additional_income_per_day": additional_income,
            "payback_days": payback_days(additional_income, modernization_cost),
        }
