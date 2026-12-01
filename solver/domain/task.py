"""Задача линейного программирования как доменный объект.

`OptimizationTask` — единая точка входа для коэффициентов целевой функции,
направления оптимизации и набора ограничений. Она умеет разбирать оба
формата входных данных (экспертный словарь и «человеческое» описание),
проверять допустимость плана и строить изменённые сценарии.
"""

from __future__ import annotations

from solver.domain.constraint import Constraint
from solver.domain.validation import Objective, as_finite_number

MAX_RESOURCES = 10


class OptimizationTask:
    """Задача ``F = c1*x1 + c2*x2 -> max/min`` при линейных ограничениях."""

    def __init__(self, c1, c2, objective='max', constraints=None):
        self.c1 = float(c1)
        self.c2 = float(c2)
        self.objective = objective if isinstance(objective, Objective) else Objective(objective)
        self.constraints = list(constraints or [])

    @classmethod
    def from_raw(cls, raw):
        """Строит задачу из экспертного словаря и проверяет данные."""
        if not isinstance(raw, dict) or 'c1' not in raw or 'c2' not in raw:
            raise ValueError("Необходимы коэффициенты c1 и c2")

        c1 = as_finite_number(raw['c1'], 'c1')
        c2 = as_finite_number(raw['c2'], 'c2')
        objective = Objective.parse(raw.get('objective'))
        constraints = Constraint.list_from_raw(raw.get('constraints'))
        return cls(c1, c2, objective, constraints)

    @classmethod
    def from_human(cls, data):
        """Строит задачу из «человеческого» описания производства.

        Ожидаемая структура входных данных::

            {
              "c1": 1.0, "c2": 3.0,
              "objective": "max" | "min",
              "resources": [
                {"name": "...", "unit": "...", "available": 24,
                 "usage1": 0.02, "usage2": 0.04},
                ...
              ]
            }
        """
        if not isinstance(data, dict):
            raise ValueError("Ожидается словарь с исходными данными")

        c1 = as_finite_number(data.get('c1'), 'доход за первый продукт (c1)')
        c2 = as_finite_number(data.get('c2'), 'доход за второй продукт (c2)')
        if c1 < 0 or c2 < 0:
            raise ValueError("Доход за продукт не может быть отрицательным")
        objective = Objective.parse(data.get('objective'))

        resources = data.get('resources')
        if not isinstance(resources, list) or len(resources) == 0:
            raise ValueError("Нужно указать хотя бы один ресурс")
        if len(resources) > MAX_RESOURCES:
            raise ValueError(f"Слишком много ресурсов: максимум {MAX_RESOURCES}")

        constraints = []
        for idx, res in enumerate(resources, start=1):
            if not isinstance(res, dict):
                raise ValueError(f"Ресурс №{idx} должен быть описан словарём")

            name = res.get('name') or f"Ресурс {idx}"
            unit = res.get('unit') or ''

            available = as_finite_number(
                res.get('available'),
                f"доступное количество ресурса «{name}»")
            usage1 = as_finite_number(
                res.get('usage1'),
                f"расход ресурса «{name}» на первый продукт")
            usage2 = as_finite_number(
                res.get('usage2'),
                f"расход ресурса «{name}» на второй продукт")

            if available <= 0:
                raise ValueError(
                    f"Доступное количество ресурса «{name}» должно быть больше нуля")
            if usage1 < 0 or usage2 < 0:
                raise ValueError(f"Расход ресурса «{name}» не может быть отрицательным")
            if usage1 == 0 and usage2 == 0:
                raise ValueError(f"Ресурс «{name}» не расходуется ни на один продукт")

            constraints.append(Constraint(
                usage1, usage2, available, name=name, unit=unit))

        return cls(c1, c2, objective, constraints)

    @property
    def sense(self):
        """Знак направления: 1 для максимума и -1 для минимума."""
        return self.objective.sense

    @property
    def is_minimization(self):
        """True, если задача решается на минимум."""
        return self.objective.is_minimization

    def to_dict(self):
        """Возвращает задачу в виде словаря для API и JSON-хранилища."""
        return {
            "c1": self.c1,
            "c2": self.c2,
            "objective": self.objective.name,
            "constraints": [constraint.to_dict() for constraint in self.constraints],
        }

    def constraints_as_dicts(self):
        """Ограничения в «плоском» виде — для вычислительных функций."""
        return [constraint.to_dict() for constraint in self.constraints]

    def objective_value(self, x1, x2):
        """Вычисляет значение целевой функции F = c1*x1 + c2*x2."""
        return self.c1 * x1 + self.c2 * x2

    def is_feasible(self, x1, x2):
        """Проверяет неотрицательность плана и все ограничения."""
        if x1 < 0 or x2 < 0:
            return False
        return all(constraint.is_satisfied(x1, x2) for constraint in self.constraints)

    def with_equipment_delta(self, delta_percent):
        """Возвращает задачу с изменённым на delta_percent % расходом ресурсов."""
        if not self.constraints:
            raise ValueError("Для анализа чувствительности нужно хотя бы одно ограничение")
        return OptimizationTask(
            self.c1, self.c2, self.objective,
            [self.constraints[0].scaled(delta_percent)] + self.constraints[1:],
        )

    def with_income_delta(self, delta_percent):
        """Возвращает задачу с доходом, изменённым на delta_percent %."""
        factor = 1 + delta_percent / 100.0
        return OptimizationTask(
            self.c1 * factor, self.c2 * factor, self.objective,
            [constraint.copy() for constraint in self.constraints],
        )

    def __repr__(self):
        return (f'<OptimizationTask F={self.c1}x1 + {self.c2}x2 -> '
                f'{self.objective.name}, constraints={len(self.constraints)}>')
