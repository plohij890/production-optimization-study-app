"""Метод Хука-Дживса как объект-стратегия."""

from __future__ import annotations

from solver.domain.params import HookeParams
from solver.domain.result import OptimizationResult
from solver.hooke_jeeves import solve_hooke
from solver.methods.base import OptimizationMethod


class HookeJeevesMethod(OptimizationMethod):
    """Поиск по координатным направлениям и по образцу."""

    name = 'hooke'
    evaluations_kind = 'пробы'

    @staticmethod
    def _raw_params(data, flat=False):
        """Достаёт параметры метода Хука-Дживса из запроса.

        flat=True — параметры лежат прямо в теле запроса (прямой вызов
        /api/solve/hooke), иначе они могут быть вложены в hooke_params.
        """
        if flat:
            return data
        params = data.get('hooke_params')
        if params is None:
            params = {key: data[key] for key in ('x0', 'h0', 'alpha', 'eps')
                      if key in data}
        return params

    def solve(self, task, data=None, flat=False):
        """Проверяет параметры и запускает поиск."""
        data = data or {}
        params = HookeParams.from_raw(self._raw_params(data, flat))
        raw = solve_hooke(task.to_dict(), params.x0, params.h0,
                          params.alpha, params.eps)
        return OptimizationResult.from_dict(raw), params.to_dict()
