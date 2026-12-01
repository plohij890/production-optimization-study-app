"""Базовые проверки значений и направление оптимизации.

Модуль не зависит от остальных частей проекта и служит фундаментом для
доменных объектов (`Constraint`, `OptimizationTask`, параметры методов).
"""

from __future__ import annotations

import math

OBJECTIVES = ('max', 'min')


class Objective:
    """Направление оптимизации задачи — максимум или минимум.

    Класс-значение: хранит нормализованное имя направления и умеет
    подсказывать знак для сравнения вариантов. Благодаря этому решатели
    не работают с «сырыми» строками напрямую.
    """

    MAX = 'max'
    MIN = 'min'
    ALLOWED = OBJECTIVES

    def __init__(self, value: str = MAX):
        self.name = self.parse(value)

    @classmethod
    def parse(cls, value) -> str:
        """Проверяет направление оптимизации и возвращает 'max' или 'min'."""
        if value is None or str(value).strip() == '':
            return cls.MAX
        objective = str(value).strip().lower()
        if objective not in cls.ALLOWED:
            raise ValueError(
                "Направление оптимизации должно быть 'max' (максимум) "
                "или 'min' (минимум)")
        return objective

    @property
    def is_minimization(self) -> bool:
        """True, если задача решается на минимум."""
        return self.name == self.MIN

    @property
    def sense(self) -> float:
        """Знак направления: 1 для максимума и -1 для минимума."""
        return -1.0 if self.is_minimization else 1.0

    def __str__(self) -> str:
        return self.name

    def __repr__(self) -> str:
        return f'<Objective {self.name}>'


def as_finite_number(value, field):
    """Приводит значение к конечному float или сообщает, какое поле некорректно."""
    try:
        number = float(value)
    except (TypeError, ValueError):
        raise ValueError(f"Поле «{field}» должно быть числом") from None
    if not math.isfinite(number):
        raise ValueError(f"Поле «{field}» должно быть конечным числом")
    return number


def parse_objective(value):
    """Проверяет направление оптимизации и возвращает 'max' или 'min'."""
    return Objective.parse(value)


def objective_sign(objective):
    """Возвращает 1 для максимума и -1 для минимума."""
    return Objective(objective).sense
