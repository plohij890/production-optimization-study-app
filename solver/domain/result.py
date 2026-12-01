"""Результат работы численного метода."""

from __future__ import annotations


class OptimizationResult:
    """Итог расчёта: оптимальная точка, значение F и трассировка.

    Класс хранит только те показатели, которые реально вернул метод
    (например, у метода сетки нет числа итераций, а у симплекса — счётчика
    допустимых точек), поэтому `to_dict()` не добавляет лишних полей.
    """

    def __init__(self, best_point, best_value, evaluations=0, time_ms=0.0,
                 iterations=None, feasible_count=None, total_count=None,
                 trace=None):
        self.best_point = [best_point[0], best_point[1]]
        self.best_value = best_value
        self.evaluations = evaluations
        self.time_ms = time_ms
        self.iterations = iterations
        self.feasible_count = feasible_count
        self.total_count = total_count
        self.trace = trace

    @classmethod
    def from_dict(cls, data):
        """Оборачивает словарь, который вернул вычислительный алгоритм."""
        return cls(
            best_point=data['best_point'],
            best_value=data['best_value'],
            evaluations=data.get('evaluations', 0),
            time_ms=data.get('time_ms', 0.0),
            iterations=data.get('iterations'),
            feasible_count=data.get('feasible_count'),
            total_count=data.get('total_count'),
            trace=data.get('trace'),
        )

    @property
    def x1(self):
        """Первая координата оптимального плана."""
        return self.best_point[0]

    @property
    def x2(self):
        """Вторая координата оптимального плана."""
        return self.best_point[1]

    def to_dict(self):
        """Возвращает результат в формате, ожидаемом фронтендом и API."""
        data = {
            'best_point': [self.best_point[0], self.best_point[1]],
            'best_value': self.best_value,
            'evaluations': self.evaluations,
            'time_ms': self.time_ms,
        }
        if self.iterations is not None:
            data['iterations'] = self.iterations
        if self.feasible_count is not None:
            data['feasible_count'] = self.feasible_count
        if self.total_count is not None:
            data['total_count'] = self.total_count
        data['trace'] = self.trace
        return data

    def __getitem__(self, key):
        """Совместимость со словарным доступом, который был раньше."""
        return self.to_dict()[key]

    def __repr__(self):
        return (f'<OptimizationResult point={self.best_point} '
                f'F={self.best_value}>')
