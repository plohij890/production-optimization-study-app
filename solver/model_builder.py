"""Построение математической модели из «человеческих» входных данных.

Пользователь заполняет понятные поля (доход за продукт, доступные ресурсы,
расход ресурса на каждый продукт), а этот модуль превращает их в стандартный
набор коэффициентов для солверов:
"""

from __future__ import annotations

from solver.domain.model import MathModel
from solver.domain.task import MAX_RESOURCES, OptimizationTask

__all__ = [
    'MAX_RESOURCES',
    'build_coeffs_from_human',
    'build_latex',
    'build_model_text',
]


def build_coeffs_from_human(data):
    """Строит стандартные coeffs из человеческого описания задачи."""
    return OptimizationTask.from_human(data).to_dict()


def build_latex(coeffs):
    """LaTeX-представление модели для отображения через MathJax."""
    return MathModel(coeffs).to_latex()


def build_model_text(coeffs):
    """Та же модель в обычном текстовом виде."""
    return MathModel(coeffs).to_text()
