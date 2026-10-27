import pytest
import uuid
from app import create_app
from models import User
from extensions import db

@pytest.fixture
def client():
    app = create_app()
    app.config['TESTING'] = True
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
    with app.test_client() as client:
        with app.app_context():
            db.create_all()
        yield client

@pytest.fixture
def auth_client():
    app = create_app()
    app.config['TESTING'] = True
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
    with app.test_client() as client:
        with app.app_context():
            db.create_all()
            unique_user = f"user_{uuid.uuid4().hex[:6]}"
            u = User(username=unique_user)
            u.set_password('password')
            db.session.add(u)
            db.session.commit()
            client.post('/auth/login', data={'username': unique_user, 'password': 'password'})
        yield client
        with app.app_context():
            db.drop_all()

def test_index_anonymous(client):
    assert client.get('/').status_code == 200

def test_index_authenticated(auth_client):
    assert auth_client.get('/').status_code == 200

def test_solve_requires_login(client):
    assert client.get('/solve').status_code == 302

def test_compare_page_loads_js(auth_client):
    response = auth_client.get('/compare')
    assert b'compare.js' in response.data

def test_profile_page_loads_js(auth_client):
    response = auth_client.get('/profile')
    assert response.status_code == 200
    assert b'profile.js' in response.data
    assert b'load-more' in response.data

def test_profile_shows_runs_count(auth_client):
    response = auth_client.get('/profile')
    assert response.status_code == 200
    assert 'Всего запусков'.encode('utf-8') in response.data

def test_history_redirects(auth_client):
    response = auth_client.get('/history')
    assert response.status_code == 302
    assert '/profile' in response.headers['Location']

def test_task_page(auth_client):
    response = auth_client.get('/task')
    assert response.status_code == 200

def test_task_page_loads_js(auth_client):
    response = auth_client.get('/task')
    assert response.status_code == 200
    assert b'model_builder.js' in response.data
    assert b'task.js' in response.data

def test_analysis_page(auth_client):
    response = auth_client.get('/analysis')
    assert response.status_code == 200
    assert b'sensitivity.js' in response.data

def test_sensitivity_redirects(auth_client):
    response = auth_client.get('/sensitivity')
    assert response.status_code == 302
    assert '/analysis' in response.headers['Location']

def test_history_detail_loads_js(auth_client):
    response = auth_client.get('/history/1')
    assert b'history_detail.js' in response.data

def test_about(client):
    assert client.get('/about').status_code == 200

