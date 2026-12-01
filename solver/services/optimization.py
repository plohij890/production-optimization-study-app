"""Сервис решения задач оптимизации.

Сервис связывает доменные объекты, реестр методов и формат входных
данных HTTP-запроса. Все маршруты API работают с методами через него,
а не вызывают вычислительные функции напрямую.
"""

from __future__ import annotations

from solver.domain.task import OptimizationTask
from solver.methods import default_registry


class OptimizationService:
    """Фасад над набором численных методов оптимизации."""

    def __init__(self, registry=None):
        self.registry = registry or default_registry()

    @property
    def methods(self):
        """Имена поддерживаемых методов в порядке регистрации."""
        return self.registry.names

    def resolve_task(self, data):
        """Строит задачу из «человеческого» либо экспертного ввода запроса."""
        data = data or {}
        if data.get('human') is not None:
            return OptimizationTask.from_human(data['human'])
        return OptimizationTask.from_raw(data.get('coeffs', {}))

    def run(self, method, task, data=None, flat=False):
        """Запускает метод и возвращает (OptimizationResult, параметры)."""
        if not isinstance(task, OptimizationTask):
            task = OptimizationTask.from_raw(task)
        return self.registry.get(method).solve(task, data or {}, flat)

    def select(self, requested):
        """Оставляет только известные методы; пустой выбор — все методы."""
        if not isinstance(requested, list) or not requested:
            return list(self.methods)
        methods = [name for name in requested if name in self.registry]
        return methods or list(self.methods)

    @staticmethod
    def deviations(summary, reference):
        """Считает абсолютные и относительные отклонения от точного решения."""
        difference = abs(summary['F'] - reference['F'])
        denominator = max(abs(reference['F']), 1e-9)
        return {
            'deviation_F_abs': difference,
            'deviation_F_rel': (difference / denominator) * 100,
            'deviation_x1': abs(summary['x1'] - reference['x1']),
            'deviation_x2': abs(summary['x2'] - reference['x2']),
        }

    def compare(self, task, data=None, methods=None):
        """Считает выбранные методы и сравнивает их с точным симплексом.

        Возвращает кортеж (comparison, summaries, results, params):
        сводку для фронтенда, краткие итоги по методам, полные результаты
        и использованные параметры каждого метода.
        """
        data = data or {}
        requested = methods if methods is not None else data.get('methods')

        results = {}
        params = {}
        for name in self.select(requested):
            results[name], params[name] = self.run(name, task, data)

        reference_result, _ = self.run('simplex', task, {})
        reference = {
            'method': 'simplex',
            'x1': reference_result.x1,
            'x2': reference_result.x2,
            'F': reference_result.best_value,
        }

        summaries = {}
        for name, result in results.items():
            summaries[name] = {
                'x1': result.x1,
                'x2': result.x2,
                'F': result.best_value,
                'evaluations': result.evaluations,
                'evaluations_kind': self.registry.get(name).evaluations_kind,
                'time_ms': result.time_ms,
                'iterations': result.iterations,
            }

        comparison = {'reference': reference, 'coeffs': task.to_dict()}
        for name in results:
            deviations = self.deviations(summaries[name], reference)
            comparison[name] = deviations
            comparison[f'{name}_vs_reference'] = deviations

        return comparison, summaries, results, params
