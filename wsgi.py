"""WSGI-точка входа для Gunicorn и Render."""

from app import create_app

app = create_app()
application = app
