"""Сервис подготовки данных для PDF-отчёта."""

from __future__ import annotations

from solver.report import build_report


class ReportService:
    """Собирает контекст отчёта по сохранённому запуску."""

    def build(self, run):
        """Возвращает описание метода, результата и проверок ограничений."""
        result = run.to_result()
        point = [result.x1 or 0.0, result.x2 or 0.0]
        value = result.best_value if result.best_value is not None else 0.0
        return build_report(
            run.method, run.get_coeffs(), point, value, run.get_params())

    @staticmethod
    def trace_rows(run, limit=50):
        """Готовит строки трассировки для PDF-отчёта."""
        trace = run.get_trace()
        if run.method == 'hooke':
            return trace[:limit] if isinstance(trace, list) else []
        if run.method == 'grid':
            return trace.get('best_history', [])[:limit]
        rows = []
        for iteration in (trace.get('iterations') or [])[:limit]:
            rows.append({
                'type': 'симплекс',
                'from_point': iteration.get('basis'),
                'to_point': iteration.get('entering'),
                'value_before': iteration.get('objective'),
                'value_after': iteration.get('leaving'),
                'step_sizes': None,
            })
        return rows
