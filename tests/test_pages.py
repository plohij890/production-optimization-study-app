import pytest
import uuid
from app import create_app
from config import TestingConfig
from models import User
from extensions import db

@pytest.fixture
def client():
    app = create_app(TestingConfig)
    with app.test_client() as client:
        with app.app_context():
            db.create_all()
        yield client

@pytest.fixture
def auth_client():
    app = create_app(TestingConfig)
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
            db.session.remove()
            db.drop_all()

def test_index_anonymous(client):
    assert client.get('/').status_code == 200

def test_index_authenticated(auth_client):
    assert auth_client.get('/').status_code == 200

def test_index_has_task_and_method_cards(client):
    response = client.get('/')
    page = response.data.decode('utf-8')
    assert 'ОПР' in page
    for title in ('Постановка задачи', 'Симплекс-метод',
                  'Метод прямого перебора по сетке', 'Метод Хука–Дживса'):
        assert title in page

def test_solve_has_session_import_and_no_json_export(auth_client):
    response = auth_client.get('/solve')
    page = response.data.decode('utf-8')
    assert 'session-file' in page
    assert 'Загрузить сохранённую сессию' in page
    assert 'load-session-btn' not in page
    assert 'Сохранить сессию (CSV)' in page
    assert "exportRun('json')" not in page

def test_history_detail_has_no_json_export(auth_client):
    response = auth_client.get('/history/1')
    page = response.data.decode('utf-8')
    assert 'export-json' not in page
    assert 'Скачать сессию (CSV)' in page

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

def test_task_page_has_objective_switcher(auth_client):
    response = auth_client.get('/task')
    page = response.data.decode('utf-8')

    assert 'name="objective"' in page
    assert 'value="max"' in page
    assert 'value="min"' in page
    assert 'Минимум' in page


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

