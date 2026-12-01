"""Симплекс-метод как объект-стратегия."""

from __future__ import annotations

from solver.domain.result import OptimizationResult
from solver.methods.base import OptimizationMethod
from solver.simplex import solve_simplex


class SimplexMethod(OptimizationMethod):
    """Табличный симплекс-метод, дающий точное решение задачи ЛП."""

    name = 'simplex'
    evaluations_kind = 'пивоты'

    def solve(self, task, data=None, flat=False):
        """Решает задачу; собственных параметров у метода нет."""
        raw = solve_simplex(task.to_dict())
        return OptimizationResult.from_dict(raw), {}
