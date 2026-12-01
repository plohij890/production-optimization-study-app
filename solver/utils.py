"""Целевая функция, проверка ограничений и параметры задачи по умолчанию.

Модуль сохраняет прежний функциональный интерфейс для совместимости,
но вся проверка данных и объектная модель живут в пакете ``solver.domain``.
"""

from __future__ import annotations

from solver.domain.constraint import (
    DEFAULT_CONSTRAINTS,
    Constraint,
    default_constraints,
)
from solver.domain.params import (
    MAX_GRID_POINTS,
    GridParams,
    HookeParams,
    compute_ranges,
)
from solver.domain.task import OptimizationTask
from solver.domain.validation import (
    OBJECTIVES,
    Objective,
    as_finite_number,
    objective_sign,
    parse_objective,
)

__all__ = [
    'MAX_GRID_POINTS',
    'OBJECTIVES',
    'DEFAULT_CONSTRAINTS',
    'Objective',
    'default_constraints',
    'parse_objective',
    'objective_sign',
    'target_function',
    'is_feasible',
    'parse_constraints',
    'parse_coeffs',
    'compute_ranges',
    'validate_grid_params',
    'validate_hooke_params',
]


def target_function(x1, x2, coeffs):
    """Вычисляет значение целевой функции F = c1*x1 + c2*x2."""
    return coeffs.get('c1', 0) * x1 + coeffs.get('c2', 0) * x2


def is_feasible(x1, x2, constraints=None):
    """Проверяет, что точка неотрицательна и удовлетворяет всем ограничениям."""
    if constraints is None:
        constraints = default_constraints()
    if x1 < 0 or x2 < 0:
        return False
    for constraint in constraints:
        if constraint["a1"] * x1 + constraint["a2"] * x2 > constraint["b"] + 1e-9:
            return False
    return True


def _as_finite_number(value, field):
    """Приводит значение к конечному float или сообщает, какое поле некорректно."""
    return as_finite_number(value, field)


def parse_constraints(raw):
    """Проверяет список ограничений и приводит коэффициенты к float.

    Пустой список допустим — тогда задача решается без ограничений
    (только x1, x2 >= 0).
    """
    return [constraint.to_dict() for constraint in Constraint.list_from_raw(raw)]


def parse_coeffs(raw):
    """Проверяет коэффициенты задачи и подставляет ограничения по умолчанию."""
    return OptimizationTask.from_raw(raw).to_dict()


def validate_grid_params(params, constraints=None):
    """Проверяет параметры метода сетки и возвращает шаг, диапазоны и режим вывода."""
    return GridParams.from_raw(params, constraints).as_tuple()


def validate_hooke_params(params):
    """Проверяет параметры метода Хука-Дживса."""
    return HookeParams.from_raw(params).as_tuple()
