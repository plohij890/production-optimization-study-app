"""Базовый интерфейс численного метода оптимизации (паттерн «Стратегия»)."""

from __future__ import annotations

from abc import ABC, abstractmethod


class OptimizationMethod(ABC):
    """Абстрактный численный метод оптимизации.

    Каждый наследник сам решает, как разобрать свои параметры и какой
    вычислительный алгоритм вызвать. Остальной код работает с методами
    через этот единый интерфейс.
    """

    name = ''
    evaluations_kind = ''

    @abstractmethod
    def solve(self, task, data=None, flat=False):
        """Решает задачу и возвращает пару (OptimizationResult, параметры)."""
        raise NotImplementedError

    def __repr__(self):
        return f'<{type(self).__name__} {self.name}>'
