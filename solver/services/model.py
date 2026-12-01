"""Сервис построения математической модели."""

from __future__ import annotations

from solver.domain.model import MathModel
from solver.domain.task import OptimizationTask


class ModelService:
    """Превращает «человеческий» ввод в модель задачи и её отображения."""

    def build(self, human):
        """Возвращает коэффициенты, LaTeX-представление и текст модели."""
        task = OptimizationTask.from_human(human)
        coeffs = task.to_dict()
        model = MathModel(coeffs)
        return {
            'coeffs': coeffs,
            'latex': model.to_latex(),
            'model_text': model.to_text(),
        }
