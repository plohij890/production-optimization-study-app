import pytest
from models import Run, User
from extensions import db

def test_compare_success(auth_client):
    data = {
        "coeffs": {"c1": 1, "c2": 3},
        "grid_params": {"h": 10},
        "hooke_params": {"x0": [0, 0], "h0": 100}
    }
    res = auth_client.post('/api/compare', json=data)
    assert res.status_code == 200
    assert 'grid' in res.json and 'hooke' in res.json
    assert 'comparison' in res.json
    assert 'reference' in res.json['comparison']
    assert 'grid_vs_reference' in res.json['comparison']
    assert 'hooke_vs_reference' in res.json['comparison']
    assert Run.query.filter_by(method='grid').count() > 0

def test_compare_three_methods(auth_client):
    """Сравнение возвращает три метода и полный блок comparison."""
    data = {
        "coeffs": {"c1": 1, "c2": 3},
        "grid_params": {"h": 10},
        "hooke_params": {"x0": [0, 0], "h0": 100},
        "simplex_params": {}
    }
    res = auth_client.post('/api/compare', json=data)
    assert res.status_code == 200
    for m in ('grid', 'hooke', 'simplex'):
        assert m in res.json
        assert 'run_id' in res.json[m]
        assert 'F' in res.json[m]
    comp = res.json['comparison']
    for m in ('grid', 'hooke', 'simplex'):
        assert m in comp
        assert 'deviation_F_abs' in comp[m]
        assert 'deviation_x1' in comp[m]
    assert 'simplex_vs_reference' in comp
    assert Run.query.filter_by(method='simplex').count() > 0

def test_compare_simplex_matches_reference(auth_client):
    """Симплекс даёт точный оптимум F = 1400."""
    data = {
        "coeffs": {"c1": 1, "c2": 3},
        "grid_params": {"h": 10},
        "hooke_params": {"x0": [0, 0], "h0": 100}
    }
    res = auth_client.post('/api/compare', json=data)
    assert res.status_code == 200
    assert res.json['simplex']['F'] == 1400.0
    assert res.json['simplex']['x1'] == 800.0
    assert res.json['simplex']['x2'] == 200.0

def test_compare_selected_methods(auth_client):
    """Можно сравнивать только выбранные методы (methods)."""
    data = {
        "coeffs": {"c1": 1, "c2": 3},
        "grid_params": {"h": 10},
        "hooke_params": {"x0": [0, 0], "h0": 100},
        "methods": ["simplex", "grid"]
    }
    res = auth_client.post('/api/compare', json=data)
    assert res.status_code == 200
    assert 'simplex' in res.json
    assert 'grid' in res.json
    assert 'hooke' not in res.json
    assert 'simplex_vs_reference' in res.json['comparison']
    assert 'grid_vs_reference' in res.json['comparison']
    assert Run.query.filter_by(method='hooke').count() == 0

def test_compare_single_method(auth_client):
    """Сравнение только симплекса возвращает только его."""
    data = {
        "coeffs": {"c1": 1, "c2": 3},
        "grid_params": {"h": 10},
        "hooke_params": {"x0": [0, 0], "h0": 100},
        "methods": ["simplex"]
    }
    res = auth_client.post('/api/compare', json=data)
    assert res.status_code == 200
    assert set(res.json.keys()) == {'simplex', 'comparison'}
    assert res.json['simplex']['F'] == 1400.0

def test_export_pdf_returns_503_or_200(auth_client):
    r = auth_client.post('/api/solve/grid', json={'coeffs': {'c1': 1, 'c2': 3}, 'h': 10}).json
    payload = {'run_id': r['run_id'], 'plot_base64': None}
    res = auth_client.post('/api/export/pdf', json=payload)
    assert res.status_code in (200, 503)

def test_export_csv_is_session_file(auth_client):
    """CSV содержит параметры сессии и пригоден для повторной загрузки."""
    r = auth_client.post('/api/solve/grid', json={'coeffs': {'c1': 1, 'c2': 3}, 'h': 10}).json
    res = auth_client.get(f'/api/export/{r["run_id"]}.csv')
    assert res.status_code == 200
    assert res.headers['Content-Type'] == 'text/csv; charset=utf-8'
    assert res.data.startswith(b'\xef\xbb\xbf')

    text = res.data.decode('utf-8-sig')
    assert text.splitlines()[0] == 'section,field,index,value'
    assert 'meta,method,,grid' in text
    assert 'constraint,a1,1,0.02' in text
    assert 'params,h,,10' in text

def test_export_json_removed(auth_client):
    r = auth_client.post('/api/solve/grid', json={'coeffs': {'c1': 1, 'c2': 3}, 'h': 10}).json
    res = auth_client.get(f'/api/export/{r["run_id"]}.json')
    assert res.status_code == 404

def test_export_other_user(auth_client, app):
    from models import User, Run
    from extensions import db
    with app.app_context():
        u1 = User(username='o1'); u1.set_password('p'); db.session.add(u1)
        db.session.commit()
        r = Run(user_id=u1.id, method='grid', coeffs_json='{"best_history": []}', method_params_json='{}', trace_json='{"best_history": []}')
        db.session.add(r); db.session.commit()
        run_id = r.id

    res = auth_client.get(f'/api/export/{run_id}.csv')
    assert res.status_code == 403
