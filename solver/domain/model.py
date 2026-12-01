"""Представление математической модели в LaTeX и обычном тексте."""

from __future__ import annotations


class MathModel:
    """Отображаемая модель задачи: целевая функция и ограничения."""

    def __init__(self, coeffs):
        self.coeffs = coeffs

    @property
    def direction(self):
        """Направление оптимизации для текста модели."""
        return 'min' if self.coeffs.get('objective') == 'min' else 'max'

    @staticmethod
    def format_number(value):
        """Форматирует число для LaTeX/текста без лишних нулей."""
        num = float(value)
        if num == int(num):
            return str(int(num))
        return ('%.6f' % num).rstrip('0').rstrip('.')

    def to_latex(self):
        """LaTeX-представление модели для отображения через MathJax."""
        lines = [
            "F = %s x_1 + %s x_2 \\to \\%s" % (
                self.format_number(self.coeffs['c1']),
                self.format_number(self.coeffs['c2']),
                self.direction)
        ]
        for constraint in self.coeffs['constraints']:
            lines.append("%s x_1 + %s x_2 \\le %s" % (
                self.format_number(constraint['a1']),
                self.format_number(constraint['a2']),
                self.format_number(constraint['b'])))
        lines.append("x_1, x_2 \\ge 0")
        return "\n".join(lines)

    def to_text(self):
        """Та же модель в обычном текстовом виде."""
        lines = [
            "F = %s*x1 + %s*x2 -> %s" % (
                self.format_number(self.coeffs['c1']),
                self.format_number(self.coeffs['c2']),
                self.direction)
        ]
        for constraint in self.coeffs['constraints']:
            label = constraint.get('name')
            suffix = f"   ({label})" if label else ""
            lines.append("%s*x1 + %s*x2 <= %s%s" % (
                self.format_number(constraint['a1']),
                self.format_number(constraint['a2']),
                self.format_number(constraint['b']),
                suffix))
        lines.append("x1, x2 >= 0")
        return "\n".join(lines)

    def __repr__(self):
        return f'<MathModel {self.direction}>'
