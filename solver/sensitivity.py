"""Анализ чувствительности: влияние ресурсов и дохода на оптимальное решение."""

from copy import deepcopy


def _first_constraint(coeffs):
    """Возвращает ограничение первого ресурса, проверяя его наличие."""
    constraints = coeffs.get('constraints') or []
    if not constraints:
        raise ValueError("Для анализа чувствительности нужно хотя бы одно ограничение")
    return constraints[0]


def apply_equipment_delta(coeffs, delta_percent):
    """Изменяет расход первого ресурса на delta_percent процентов."""
    new_coeffs = deepcopy(coeffs)
    constraint = _first_constraint(new_coeffs)
    constraint['a1'] *= (1 + delta_percent / 100.0)
    constraint['a2'] *= (1 + delta_percent / 100.0)
    return new_coeffs


def apply_income_delta(coeffs, delta_percent):
    """Изменяет доход на единицу каждого продукта на delta_percent процентов."""
    new_coeffs = deepcopy(coeffs)
    new_coeffs['c1'] *= (1 + delta_percent / 100.0)
    new_coeffs['c2'] *= (1 + delta_percent / 100.0)
    return new_coeffs


def compute_shadow_price(base_F, new_F, delta_percent, base_capacity):
    """Считает цену единицы первого ресурса.

    Изменение расхода ресурса на delta_percent процентов эквивалентно
    изменению его доступного объёма на -base_capacity * delta_percent / 100,
    поэтому цена остаётся положительной и при ускорении, и при замедлении.
    """
    if not base_capacity:
        return 0.0
    delta_capacity = -base_capacity * delta_percent / 100.0
    if abs(delta_capacity) < 1e-12:
        return 0.0
    return (new_F - base_F) / delta_capacity


def payback_days(additional_income_per_day, modernization_cost):
    """Возвращает срок окупаемости в днях или None, если расчёт невозможен."""
    if modernization_cost is None:
        return None
    try:
        cost = float(modernization_cost)
    except (TypeError, ValueError):
        return None
    if cost <= 0 or additional_income_per_day is None:
        return None
    if additional_income_per_day <= 0:
        return None
    return cost / additional_income_per_day
