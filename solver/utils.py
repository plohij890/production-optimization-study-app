"""Целевая функция, проверка ограничений и параметры задачи по умолчанию."""

import math
from copy import deepcopy

import numpy as np

MAX_GRID_POINTS = 3_000_000
OBJECTIVES = ('max', 'min')

DEFAULT_CONSTRAINTS = [
    {"a1": 0.02, "a2": 0.04, "b": 24},
    {"a1": 0.1, "a2": 0.4, "b": 160},
]


def default_constraints():
    """Возвращает независимую копию ограничений по умолчанию."""
    return deepcopy(DEFAULT_CONSTRAINTS)


def parse_objective(value):
    """Проверяет направление оптимизации и возвращает 'max' или 'min'."""
    if value is None or str(value).strip() == '':
        return 'max'
    objective = str(value).strip().lower()
    if objective not in OBJECTIVES:
        raise ValueError(
            "Направление оптимизации должно быть 'max' (максимум) "
            "или 'min' (минимум)")
    return objective


def objective_sign(objective):
    """Возвращает 1 для максимума и -1 для минимума."""
    return -1.0 if parse_objective(objective) == 'min' else 1.0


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
    try:
        number = float(value)
    except (TypeError, ValueError):
        raise ValueError(f"Поле «{field}» должно быть числом") from None
    if not math.isfinite(number):
        raise ValueError(f"Поле «{field}» должно быть конечным числом")
    return number


def parse_constraints(raw):
    """Проверяет список ограничений и приводит коэффициенты к float.

    Принимает список словарей с полями a1, a2, b; необязательные name и unit
    сохраняются для отображения. Пустой список допустим — тогда задача
    решается без ограничений (только x1, x2 >= 0).
    """
    if raw is None:
        return default_constraints()
    if not isinstance(raw, list):
        raise ValueError("Ограничения должны быть списком")

    parsed = []
    for index, item in enumerate(raw, start=1):
        if not isinstance(item, dict):
            raise ValueError(f"Ограничение №{index} должно быть описано словарём")

        a1 = _as_finite_number(item.get('a1'), f"коэффициент a1 ограничения №{index}")
        a2 = _as_finite_number(item.get('a2'), f"коэффициент a2 ограничения №{index}")
        b = _as_finite_number(item.get('b'), f"запас b ограничения №{index}")

        if a1 < 0 or a2 < 0:
            raise ValueError(
                f"Коэффициенты ограничения №{index} не могут быть отрицательными")
        if b < 0:
            raise ValueError(f"Запас ограничения №{index} не может быть отрицательным")

        constraint = {"a1": a1, "a2": a2, "b": b}
        if item.get('name'):
            constraint["name"] = str(item['name'])
        if item.get('unit'):
            constraint["unit"] = str(item['unit'])
        parsed.append(constraint)

    return parsed


def parse_coeffs(raw):
    """Проверяет коэффициенты задачи и подставляет ограничения по умолчанию."""
    if not isinstance(raw, dict) or 'c1' not in raw or 'c2' not in raw:
        raise ValueError("Необходимы коэффициенты c1 и c2")

    return {
        "c1": _as_finite_number(raw['c1'], 'c1'),
        "c2": _as_finite_number(raw['c2'], 'c2'),
        "objective": parse_objective(raw.get('objective')),
        "constraints": parse_constraints(raw.get('constraints')),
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
    try:
        h = float(params.get('h', 0))
    except (TypeError, ValueError):
        raise ValueError("Шаг h должен быть числом")
    if not math.isfinite(h) or h <= 0:
        raise ValueError("Шаг h должен быть положительным конечным числом")

    if 'ranges' in params:
        raw_ranges = params['ranges']
        if isinstance(raw_ranges, dict):
            x1_range, x2_range = raw_ranges['x1'], raw_ranges['x2']
        else:
            x1_range, x2_range = raw_ranges[0], raw_ranges[1]
    else:
        computed = compute_ranges(constraints if constraints is not None else default_constraints())
        x1_range, x2_range = computed['x1'], computed['x2']

    try:
        x1_min, x1_max = float(x1_range[0]), float(x1_range[1])
        x2_min, x2_max = float(x2_range[0]), float(x2_range[1])
    except (TypeError, ValueError, IndexError):
        raise ValueError("Некорректные диапазоны перебора") from None
    if not all(math.isfinite(value) for value in (x1_min, x1_max, x2_min, x2_max)):
        raise ValueError("Границы диапазонов должны быть конечными числами")
    if x1_min > x1_max or x2_min > x2_max:
        raise ValueError("Начало диапазона не может быть больше его конца")

    x1_count = int(math.floor((x1_max - x1_min) / h + 1e-9)) + 1
    x2_count = int(math.floor((x2_max - x2_min) / h + 1e-9)) + 1
    total = x1_count * x2_count
    if total > MAX_GRID_POINTS:
        span = (x1_max - x1_min) * (x2_max - x2_min)
        recommended = math.ceil(math.sqrt(span / MAX_GRID_POINTS) * 1.05 * 100) / 100
        total_text = f"{total:,}".replace(',', ' ')
        limit_text = f"{MAX_GRID_POINTS:,}".replace(',', ' ')
        raise ValueError(
            f"Слишком мелкий шаг: {total_text} точек (максимум {limit_text}). "
            f"Увеличьте шаг h примерно до {recommended} или уменьшите диапазоны.")

    compact = params.get('compact', True)
    return h, ((x1_min, x1_max), (x2_min, x2_max)), bool(compact)


def validate_hooke_params(params):
    """Проверяет параметры метода Хука-Дживса."""
    x0 = [float(i) for i in params.get('x0', [0, 0])]
    h0 = float(params.get('h0', 100))
    alpha = float(params.get('alpha', 0.5))
    eps = float(params.get('eps', 1e-3))
    if not (0 < alpha < 1):
        raise ValueError("alpha должна быть в диапазоне (0, 1)")
    return x0, h0, alpha, eps
