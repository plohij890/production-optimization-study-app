"""Конфигурация приложения."""

import os

BASE_DIR = os.path.abspath(os.path.dirname(__file__))


class Config:
    """Настройки Flask-приложения."""

    SECRET_KEY = os.environ.get('SECRET_KEY') or 'dev-secret-key-for-optimization-project'

    SQLALCHEMY_DATABASE_URI = 'sqlite:///' + os.path.join(BASE_DIR, 'instance', 'app.db')
    SQLALCHEMY_TRACK_MODIFICATIONS = False


class TestingConfig(Config):
    """Настройки автотестов: изолированная база в памяти."""

    TESTING = True
    SQLALCHEMY_DATABASE_URI = 'sqlite:///:memory:'
    WTF_CSRF_ENABLED = False
