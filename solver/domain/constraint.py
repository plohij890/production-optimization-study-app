"""Ограничение задачи линейного программирования.

Ограничение вида ``a1*x1 + a2*x2 <= b`` инкапсулирует свои коэффициенты,
подпись ресурса и умеет проверять допустимость точки, считать остаток и
масштабироваться при анализе чувствительности.
"""

from __future__ import annotations

from copy import deepcopy

from solver.domain.validation import as_finite_number

DEFAULT_CONSTRAINTS = [
    {"a1": 0.02, "a2": 0.04, "b": 24},
    {"a1": 0.1, "a2": 0.4, "b": 160},
]


def default_constraints():
    """Возвращает независимую копию ограничений по умолчанию."""
    return deepcopy(DEFAULT_CONSTRAINTS)


class Constraint:
    """Линейное ограничение ``a1*x1 + a2*x2 <= b``."""

    def __init__(self, a1, a2, b, name=None, unit=None):
        self.a1 = a1
        self.a2 = a2
        self.b = b
        self.name = name
        self.unit = unit

    @classmethod
    def from_mapping(cls, raw, index=1):
        """Создаёт ограничение из словаря, проверяя коэффициенты.

        index используется только в тексте ошибки, чтобы пользователь
        понимал, какое именно ограничение заполнено неверно.
        """
        if not isinstance(raw, dict):
            raise ValueError(f"Ограничение №{index} должно быть описано словарём")

        a1 = as_finite_number(raw.get('a1'), f"коэффициент a1 ограничения №{index}")
        a2 = as_finite_number(raw.get('a2'), f"коэффициент a2 ограничения №{index}")
        b = as_finite_number(raw.get('b'), f"запас b ограничения №{index}")

        if a1 < 0 or a2 < 0:
            raise ValueError(
                f"Коэффициенты ограничения №{index} не могут быть отрицательными")
        if b < 0:
            raise ValueError(f"Запас ограничения №{index} не может быть отрицательным")

        name = str(raw['name']) if raw.get('name') else None
        unit = str(raw['unit']) if raw.get('unit') else None
        return cls(a1, a2, b, name, unit)

    @classmethod
    def list_from_raw(cls, raw):
        """Разбирает список ограничений (None означает значения по умолчанию)."""
        if raw is None:
            return [cls(**item) for item in default_constraints()]
        if not isinstance(raw, list):
            raise ValueError("Ограничения должны быть списком")
        return [cls.from_mapping(item, index)
                for index, item in enumerate(raw, start=1)]

    def to_dict(self):
        """Возвращает ограничение в виде словаря для API и JSON-хранилища."""
        data = {"a1": self.a1, "a2": self.a2, "b": self.b}
        if self.name:
            data["name"] = self.name
        if self.unit:
            data["unit"] = self.unit
        return data

    def usage(self, x1, x2):
        """Сколько ресурса расходуется планом (x1, x2)."""
        return self.a1 * x1 + self.a2 * x2

    def slack(self, x1, x2):
        """Остаток ресурса для плана (x1, x2)."""
        return self.b - self.usage(x1, x2)

    def is_satisfied(self, x1, x2, tolerance=1e-9):
        """Проверяет, что план не превышает запас ресурса."""
        return self.usage(x1, x2) <= self.b + tolerance

    def scaled(self, percent):
        """Возвращает копию ограничения с расходом, изменённым на percent %."""
        factor = 1 + percent / 100.0
        return Constraint(self.a1 * factor, self.a2 * factor, self.b,
                          self.name, self.unit)

    def copy(self):
        """Возвращает независимую копию ограничения."""
        return Constraint(self.a1, self.a2, self.b, self.name, self.unit)

    def __repr__(self):
        return (f'<Constraint {self.a1}x1 + {self.a2}x2 <= {self.b}>')
