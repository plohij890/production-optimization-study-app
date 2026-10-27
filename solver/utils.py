"""Целевая функция, проверка ограничений и параметры задачи по умолчанию."""

from copy import deepcopy

import numpy as np

DEFAULT_CONSTRAINTS = [
    {"a1": 0.02, "a2": 0.04, "b": 24},
    {"a1": 0.1, "a2": 0.4, "b": 160},
]


def default_constraints():
    """Возвращает независимую копию ограничений по умолчанию."""
    return deepcopy(DEFAULT_CONSTRAINTS)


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


def parse_coeffs(raw):
    """Проверяет коэффициенты задачи и подставляет ограничения по умолчанию."""
    if not isinstance(raw, dict) or 'c1' not in raw or 'c2' not in raw:
        raise ValueError("Необходимы коэффициенты c1 и c2")

    constraints = raw.get('constraints')
    return {
        "c1": float(raw['c1']),
        "c2": float(raw['c2']),
        "constraints": deepcopy(constraints) if constraints is not None else default_constraints(),
    }


def compute_ranges(constraints):
    """Оценивает диапазоны изменения x1 и x2 по ограничениям."""
    x1_max = 0
    x2_max = 0
    for constraint in constraints:
        if constraint["a1"] > 0:
            x1_max = max(x1_max, constraint["b"] / constraint["a1"])
        if constraint["a2"] > 0:
            x2_max = max(x2_max, constraint["b"] / constraint["a2"])
    x1_max = int(np.ceil(x1_max / 100.0) * 100) if x1_max > 0 else 100
    x2_max = int(np.ceil(x2_max / 100.0) * 100) if x2_max > 0 else 100
    return {"x1": [0, x1_max], "x2": [0, x2_max]}


def validate_grid_params(params, constraints=None):
    """Проверяет параметры метода сетки и возвращает шаг, диапазоны и режим вывода."""
    h = float(params.get('h', 0))
    if h <= 0:
        raise ValueError("Шаг h должен быть положительным числом")

    if 'ranges' in params:
        ranges = params['ranges']
    else:
        ranges = compute_ranges(constraints if constraints is not None else default_constraints())

    compact = params.get('compact', True)
    return h, (
        (float(ranges['x1'][0]), float(ranges['x1'][1])),
        (float(ranges['x2'][0]), float(ranges['x2'][1])),
    ), bool(compact)


def validate_hooke_params(params):
    """Проверяет параметры метода Хука-Дживса."""
    x0 = [float(i) for i in params.get('x0', [0, 0])]
    h0 = float(params.get('h0', 100))
    alpha = float(params.get('alpha', 0.5))
    eps = float(params.get('eps', 1e-3))
    if not (0 < alpha < 1):
        raise ValueError("alpha должна быть в диапазоне (0, 1)")
    return x0, h0, alpha, eps
