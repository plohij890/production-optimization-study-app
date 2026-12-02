"""Конфигурация приложения."""

import os

BASE_DIR = os.path.abspath(os.path.dirname(__file__))


def _database_uri():
    """Возвращает URI базы: DATABASE_URL из окружения или локальный SQLite."""
    url = os.environ.get('DATABASE_URL')
    if url:
        # Некоторые платформы отдают схему postgres://, SQLAlchemy ждёт postgresql://.
        if url.startswith('postgres://'):
            url = 'postgresql://' + url[len('postgres://'):]
        return url
    return 'sqlite:///' + os.path.join(BASE_DIR, 'instance', 'app.db')


class Config:
    """Настройки Flask-приложения."""

    SECRET_KEY = os.environ.get('SECRET_KEY') or 'dev-secret-key-for-optimization-project'

    SQLALCHEMY_DATABASE_URI = _database_uri()
    SQLALCHEMY_TRACK_MODIFICATIONS = False


class TestingConfig(Config):
    """Настройки автотестов: изолированная база в памяти."""

    TESTING = True
    SQLALCHEMY_DATABASE_URI = 'sqlite:///:memory:'
    WTF_CSRF_ENABLED = False
