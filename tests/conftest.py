import pytest
from app import create_app
from config import TestingConfig
from extensions import db
from models import User


@pytest.fixture
def app():
    application = create_app(TestingConfig)
    with application.app_context():
        assert db.engine.url.database == ':memory:', 'тесты должны работать с базой в памяти'
        db.create_all()
        yield application
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def auth_client(client, app):
    with app.app_context():
        user = User(username='testuser')
        user.set_password('password')
        db.session.add(user)
        db.session.commit()
    client.post('/auth/login', data={'username': 'testuser', 'password': 'password'})
    return client
