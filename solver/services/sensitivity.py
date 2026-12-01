"""Сервис анализа чувствительности.

Пересчитывает задачу при изменении расхода ресурса и дохода, считает
прирост, теневую цену ресурса и срок окупаемости модернизации.
"""

from __future__ import annotations

from solver.domain.task import OptimizationTask
from solver.report import describe_sensitivity_scenario, sensitivity_verdict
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

        Базовое решение сохраняется в историю, чтобы его можно было выгрузить
        в CSV/PDF и открыть на вкладке анализа повторно.
        """
        data = data or {}
        base_run_id = data.get('base_run_id')
        base_params = None

        if base_run_id:
            try:
                base_run_id = int(base_run_id)
            except (TypeError, ValueError):
                raise ValueError("base_run_id должен быть целым числом") from None
            base_run = self.history.get_own(user, base_run_id)
            if base_run is None:
                return None
            task = base_run.to_task()
            base_result = base_run.to_result()
        else:
            if data.get('coeffs') is None:
                raise ValueError(
                    "Передайте коэффициенты задачи (coeffs) "
                    "или сохранённый запуск (base_run_id)")
            task = OptimizationTask.from_raw(data['coeffs'])
            base_result, base_params = self.optimizer.run(method, task, data)
            base_run = self.history.record(
                user, method, task, base_result, base_params or {})

        new_task = (task
                    .with_equipment_delta(delta_equip)
                    .with_income_delta(delta_income))
        new_result, _ = self.optimizer.run(method, new_task, data)

        payload = self.payload(task, base_result, new_task, new_result,
                               delta_equip, data.get('modernization_cost'),
                               delta_income)

        self.history.record_sensitivity(
            user, base_run_id, delta_equip, delta_income, method, new_result)
        self.history.commit()

        payload['base_run_id'] = base_run.id
        payload['run_id'] = base_run.id
        return payload

    @staticmethod
    def payload(task, base_result, new_task, new_result, delta_equip,
                modernization_cost=None, delta_income=0.0):
        """Формирует тело ответа анализа чувствительности."""
        base_value = base_result.best_value
        sense = task.sense
        raw_change = new_result.best_value - base_value
        additional_income = sense * raw_change
        base_capacity = task.constraints[0].b
        objective = 'min' if sense < 0 else 'max'
        shadow_price = sense * compute_shadow_price(
            base_value, new_result.best_value, delta_equip, base_capacity)
        payback = payback_days(additional_income, modernization_cost)

        scenario = {
            'F_new': new_result.best_value,
            'point': [new_result.x1, new_result.x2],
            'gain': raw_change,
            'benefit': additional_income,
        }
        if abs(delta_equip) > 1e-9 and abs(delta_income) > 1e-9:
            kind = 'combined'
        elif abs(delta_equip) > 1e-9:
            kind = 'equipment'
        else:
            kind = 'income'

        conclusion = describe_sensitivity_scenario(
            kind,
            [base_result.x1, base_result.x2],
            base_value,
            scenario,
            objective,
            shadow_price=shadow_price if abs(delta_equip) > 1e-9 else None,
            allowed_cost_100=(max(additional_income, 0.0) * 100.0
                              if abs(delta_equip) > 1e-9 else None),
            modernization_cost=modernization_cost,
            payback=payback,
            delta_equip=delta_equip,
            delta_income=delta_income,
        )
        verdict = sensitivity_verdict(
            [base_result.x1, base_result.x2], [scenario])
        conclusions = [conclusion]
        summary = ' '.join(conclusions + [verdict])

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
            "objective": objective,
            "shadow_price_capacity": shadow_price,
            "additional_income_per_day": additional_income,
            "payback_days": payback,
            "conclusions": conclusions,
            "verdict": verdict,
            "summary": summary,
        }
