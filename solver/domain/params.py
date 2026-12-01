"""Параметры численных методов и оценка диапазонов перебора."""

from __future__ import annotations

import math

import numpy as np

from solver.domain.constraint import default_constraints

MAX_GRID_POINTS = 3_000_000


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


class GridParams:
    """Проверенные параметры метода сетки: шаг, диапазоны и режим вывода."""

    def __init__(self, h, ranges, compact=True):
        self.h = h
        self.ranges = ranges
        self.compact = compact

    @classmethod
    def from_raw(cls, params, constraints=None):
        """Проверяет параметры метода сетки и возвращает объект параметров."""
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
            computed = compute_ranges(
                constraints if constraints is not None else default_constraints())
            x1_range, x2_range = computed['x1'], computed['x2']

        try:
            x1_min, x1_max = float(x1_range[0]), float(x1_range[1])
            x2_min, x2_max = float(x2_range[0]), float(x2_range[1])
        except (TypeError, ValueError, IndexError):
            raise ValueError("Некорректные диапазоны перебора") from None
        if not all(math.isfinite(value)
                   for value in (x1_min, x1_max, x2_min, x2_max)):
            raise ValueError("Границы диапазонов должны быть конечными числами")
        if x1_min > x1_max or x2_min > x2_max:
            raise ValueError("Начало диапазона не может быть больше его конца")

        x1_count = int(math.floor((x1_max - x1_min) / h + 1e-9)) + 1
        x2_count = int(math.floor((x2_max - x2_min) / h + 1e-9)) + 1
        total = x1_count * x2_count
        if total > MAX_GRID_POINTS:
            span = (x1_max - x1_min) * (x2_max - x2_min)
            recommended = math.ceil(
                math.sqrt(span / MAX_GRID_POINTS) * 1.05 * 100) / 100
            total_text = f"{total:,}".replace(',', ' ')
            limit_text = f"{MAX_GRID_POINTS:,}".replace(',', ' ')
            raise ValueError(
                f"Слишком мелкий шаг: {total_text} точек (максимум {limit_text}). "
                f"Увеличьте шаг h примерно до {recommended} или уменьшите диапазоны.")

        compact = params.get('compact', True)
        return cls(h, ((x1_min, x1_max), (x2_min, x2_max)), bool(compact))

    def as_tuple(self):
        """Возвращает параметры в порядке, привычном функциям-решателям."""
        return self.h, self.ranges, self.compact

    def to_dict(self):
        """Параметры в виде словаря для сохранения в истории."""
        return {'h': self.h, 'ranges': self.ranges, 'compact': self.compact}

    def __repr__(self):
        return f'<GridParams h={self.h} ranges={self.ranges}>'


class HookeParams:
    """Проверенные параметры метода Хука-Дживса."""

    def __init__(self, x0, h0=100.0, alpha=0.5, eps=1e-3):
        self.x0 = x0
        self.h0 = h0
        self.alpha = alpha
        self.eps = eps

    @classmethod
    def from_raw(cls, params):
        """Проверяет параметры метода Хука-Дживса."""
        x0 = [float(i) for i in params.get('x0', [0, 0])]
        h0 = float(params.get('h0', 100))
        alpha = float(params.get('alpha', 0.5))
        eps = float(params.get('eps', 1e-3))
        if not (0 < alpha < 1):
            raise ValueError("alpha должна быть в диапазоне (0, 1)")
        return cls(x0, h0, alpha, eps)

    def as_tuple(self):
        """Возвращает параметры в порядке, привычном функции-решателю."""
        return self.x0, self.h0, self.alpha, self.eps

    def to_dict(self):
        """Параметры в виде словаря для сохранения в истории."""
        return {'x0': self.x0, 'h0': self.h0,
                'alpha': self.alpha, 'eps': self.eps}

    def __repr__(self):
        return f'<HookeParams x0={self.x0} h0={self.h0} alpha={self.alpha} eps={self.eps}>'
