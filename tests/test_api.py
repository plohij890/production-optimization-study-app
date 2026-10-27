import pytest
from models import Run, User
from extensions import db

def test_solve_grid_requires_auth(client):
    res = client.post('/api/solve/grid', json={'coeffs': {'c1': 1, 'c2': 3}, 'h': 10})
    assert res.status_code == 401

def test_solve_grid_success(auth_client):
    res = auth_client.post('/api/solve/grid', json={'coeffs': {'c1': 1, 'c2': 3}, 'h': 10})
    assert res.status_code == 200
    assert 'run_id' in res.json
    assert db.session.get(Run, res.json['run_id']) is not None

def test_solve_grid_with_human_input(auth_client):
    """/api/solve/grid принимает «человеческий» ввод вместо coeffs."""
    human = {
        "c1": 1.0,
        "c2": 3.0,
        "resources": [
            {"name": "время работы оборудования", "unit": "ч", "available": 24,
             "usage1": 0.02, "usage2": 0.04},
            {"name": "специальный материал", "unit": "кг", "available": 160,
             "usage1": 0.1, "usage2": 0.4},
        ],
    }
    res = auth_client.post('/api/solve/grid', json={'human': human, 'h': 10})
    assert res.status_code == 200
    assert res.json['result']['best_point'] == [800.0, 200.0]
    assert res.json['result']['best_value'] == 1400.0

def test_solve_grid_invalid_coeffs(auth_client):
    res = auth_client.post('/api/solve/grid', json={'coeffs': {}, 'h': 10})
    assert res.status_code == 400

def test_solve_grid_bad_h(auth_client):
    res = auth_client.post('/api/solve/grid', json={'coeffs': {'c1': 1, 'c2': 3}, 'h': -1})
    assert res.status_code == 400


def test_solve_grid_too_small_step(auth_client):
    res = auth_client.post('/api/solve/grid', json={'coeffs': {'c1': 1, 'c2': 3}, 'h': 0.01})
    assert res.status_code == 400
    assert 'Слишком мелкий шаг' in res.json['error']

def test_solve_hooke_success(auth_client):
    res = auth_client.post('/api/solve/hooke', json={'coeffs': {'c1': 1, 'c2': 3}, 'h0': 100})
    assert res.status_code == 200
    assert 'run_id' in res.json

def test_solve_hooke_bad_alpha(auth_client):
    res = auth_client.post('/api/solve/hooke', json={'coeffs': {'c1': 1, 'c2': 3}, 'alpha': 2.0})
    assert res.status_code == 400

def test_history_returns_only_own_runs(client, app):
    from models import User, Run
    from extensions import db
    with app.app_context():
        u1 = User(username='u1'); u1.set_password('p'); db.session.add(u1)
        u2 = User(username='u2'); u2.set_password('p'); db.session.add(u2)
        db.session.commit()

    client.post('/auth/login', data={'username': 'u1', 'password': 'p'})
    client.post('/api/solve/grid', json={'coeffs': {'c1': 1, 'c2': 3}, 'h': 10})
    client.post('/auth/logout')

    client.post('/auth/login', data={'username': 'u2', 'password': 'p'})
    res = client.get('/api/history')
    assert res.status_code == 200
    assert len(res.json['runs']) == 0

def test_history_pagination(auth_client):
    """GET /api/history поддерживает offset/limit и возвращает has_more."""
    for i in range(8):
        auth_client.post('/api/solve/grid', json={'coeffs': {'c1': 1, 'c2': 3}, 'h': 10})

    res = auth_client.get('/api/history?offset=0&limit=5')
    assert res.status_code == 200
    assert len(res.json['runs']) == 5
    assert res.json['has_more'] is True
    assert res.json['total'] == 8

    res2 = auth_client.get('/api/history?offset=5&limit=5')
    assert res2.status_code == 200
    assert len(res2.json['runs']) == 3
    assert res2.json['has_more'] is False

def test_history_methods(auth_client):
    """После трёх разных solve история содержит все три метода."""
    auth_client.post('/api/solve/grid', json={'coeffs': {'c1': 1, 'c2': 3}, 'h': 10})
    auth_client.post('/api/solve/hooke', json={'coeffs': {'c1': 1, 'c2': 3}, 'h0': 100})
    auth_client.post('/api/solve/simplex', json={'coeffs': {'c1': 1, 'c2': 3}})
    res = auth_client.get('/api/history')
    methods = {r['method'] for r in res.json['runs']}
    assert {'grid', 'hooke', 'simplex'} <= methods

def test_history_detail_own(auth_client):
    r = auth_client.post('/api/solve/grid', json={'coeffs': {'c1': 1, 'c2': 3}, 'h': 10}).json
    res = auth_client.get(f'/api/history/{r["run_id"]}')
    assert res.status_code == 200
    assert 'trace' in res.json

def test_history_detail_other_user(auth_client, app):
    from models import User, Run
    from extensions import db
    with app.app_context():
        u1 = User(username='o1'); u1.set_password('p'); db.session.add(u1)
        db.session.commit()
        r = Run(user_id=u1.id, method='grid', coeffs_json='{}', method_params_json='{}', trace_json='{}')
        db.session.add(r); db.session.commit()
        run_id = r.id

    res = auth_client.get(f'/api/history/{run_id}')
    assert res.status_code == 403

def test_history_detail_not_found(auth_client):
    res = auth_client.get('/api/history/999999')
    assert res.status_code == 404
    assert res.json['error'] == 'Не найдено'

def test_load_run(auth_client):
    r = auth_client.post('/api/solve/grid', json={'coeffs': {'c1': 1, 'c2': 3}, 'h': 10}).json
    res = auth_client.post(f'/api/history/{r["run_id"]}/load')
    assert isinstance(res.json['coeffs'], dict)

def test_delete_run_own(auth_client):
    r = auth_client.post('/api/solve/grid', json={'coeffs': {'c1': 1, 'c2': 3}, 'h': 10}).json
    res = auth_client.delete(f'/api/history/{r["run_id"]}')
    assert res.status_code == 204

def test_delete_run_other_user(auth_client, app):
    from models import User, Run
    from extensions import db
    with app.app_context():
        u1 = User(username='o1'); u1.set_password('p'); db.session.add(u1)
        db.session.commit()
        r = Run(user_id=u1.id, method='grid', coeffs_json='{}', method_params_json='{}', trace_json='{}')
        db.session.add(r); db.session.commit()
        run_id = r.id

    res = auth_client.delete(f'/api/history/{run_id}')
    assert res.status_code == 403
