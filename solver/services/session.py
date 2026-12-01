"""Сервис CSV-файлов сессии."""

from __future__ import annotations

from solver.domain.task import OptimizationTask
from solver.session_io import parse_session_csv, session_to_csv


class SessionService:
    """Сериализация сессии расчёта и её восстановление из файла."""

    MAX_FILE_SIZE = 1_000_000

    def export(self, method, task, params=None):
        """Возвращает CSV-строку с параметрами сессии."""
        return session_to_csv(method, task.to_dict(), params or {})

    def export_from_run(self, run):
        """Возвращает CSV-строку сессии по сохранённому запуску."""
        return session_to_csv(run.method, run.get_coeffs(), run.get_params())

    def load(self, text):
        """Разбирает CSV-файл и возвращает (метод, задача, параметры)."""
        method, coeffs, params = parse_session_csv(text)
        return method, OptimizationTask.from_raw(coeffs), params
