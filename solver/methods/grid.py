"""Метод сетки как объект-стратегия."""

from __future__ import annotations

from solver.domain.params import GridParams
from solver.domain.result import OptimizationResult
from solver.grid import solve_grid
from solver.methods.base import OptimizationMethod


class GridMethod(OptimizationMethod):
    """Полный перебор узлов сетки с отсечением недопустимых точек."""

    name = 'grid'
    evaluations_kind = 'узлы сетки'

    @staticmethod
    def _raw_params(data, flat=False):
        """Достаёт параметры метода сетки из запроса.

        flat=True означает, что параметры лежат прямо в теле запроса
        (так работает прямой вызов /api/solve/grid), иначе они могут быть
        вложены в grid_params (так работает сравнение и импорт сессии).
        """
        if flat:
            return data
        params = data.get('grid_params')
        if params is None:
            params = {'h': data.get('h', 10)}
        return params

    def solve(self, task, data=None, flat=False):
        """Проверяет шаг и диапазоны, затем запускает перебор."""
        data = data or {}
        params = GridParams.from_raw(self._raw_params(data, flat),
                                     task.constraints_as_dicts())
        raw = solve_grid(task.to_dict(), params.h, params.ranges, params.compact)
        return OptimizationResult.from_dict(raw), params.to_dict()
