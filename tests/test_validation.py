"""Тесты валидации входных данных и защиты от типичных ошибок."""

import pytest

from extensions import db
from models import User
from solver.utils import parse_coeffs


def test_parse_coeffs_rejects_missing_constraint_field():
    with pytest.raises(ValueError, match='a1'):
        parse_coeffs({"c1": 1, "c2": 2, "constraints": [{"b": 10}]})


def test_parse_coeffs_rejects_negative_coefficients():
    with pytest.raises(ValueError, match='отрицательными'):
        parse_coeffs({"c1": 1, "c2": 2,
                      "constraints": [{"a1": -1, "a2": 0, "b": 10}]})


def test_parse_coeffs_rejects_non_finite_coefficient():
    with pytest.raises(ValueError, match='конечным'):
        parse_coeffs({"c1": float('inf'), "c2": 2})


def test_parse_coeffs_keeps_constraint_labels():
    coeffs = parse_coeffs({
        "c1": 1, "c2": 2,
        "constraints": [{"a1": 1, "a2": 2, "b": 3, "name": "Время", "unit": "ч"}],
    })
    assert coeffs['constraints'][0] == {
        "a1": 1.0, "a2": 2.0, "b": 3.0, "name": "Время", "unit": "ч"}


def test_parse_coeffs_uses_default_constraints():
    coeffs = parse_coeffs({"c1": 1, "c2": 3})
    assert len(coeffs['constraints']) == 2


def test_solve_grid_rejects_invalid_constraints(auth_client):
    payload = {
        "coeffs": {"c1": 1, "c2": 3, "constraints": [{"a1": 1}]},
        "h": 10,
    }
    res = auth_client.post('/api/solve/grid', json=payload)
    assert res.status_code == 400
    assert 'ограничени' in res.json['error']


def test_solve_grid_reports_empty_feasible_area(auth_client):
    payload = {
        "coeffs": {"c1": 1, "c2": 1, "constraints": [{"a1": 1, "a2": 1, "b": 10}]},
        "h": 10,
        "ranges": [[100, 200], [100, 200]],
    }
    res = auth_client.post('/api/solve/grid', json=payload)
    assert res.status_code == 400
    assert 'Ни одна точка' in res.json['error']


def test_sensitivity_requires_constraints(auth_client):
    payload = {
        "method": "grid",
        "coeffs": {"c1": 1, "c2": 1, "constraints": []},
        "delta_equip": -10,
    }
    res = auth_client.post('/api/sensitivity', json=payload)
    assert res.status_code == 400
    assert 'ограничение' in res.json['error']


def test_sensitivity_rejects_non_numeric_delta(auth_client):
    payload = {
        "method": "simplex",
        "coeffs": {"c1": 1, "c2": 3},
        "delta_equip": "много",
    }
    res = auth_client.post('/api/sensitivity', json=payload)
    assert res.status_code == 400
    assert 'delta_equip' in res.json['error']


def test_history_ignores_invalid_pagination(auth_client):
    res = auth_client.get('/api/history?offset=-5&limit=abc')
    assert res.status_code == 200
    assert res.json['offset'] == 0
    assert res.json['limit'] == 5


def test_login_blocks_open_redirect(client, app):
    with app.app_context():
        user = User(username='rediruser')
        user.set_password('password')
        db.session.add(user)
        db.session.commit()

    res = client.post('/auth/login?next=//example.com',
                      data={'username': 'rediruser', 'password': 'password'})
    assert res.status_code == 302
    assert res.headers['Location'] == '/'


def test_unauthorized_redirect_keeps_next(client):
    res = client.get('/solve')
    assert res.status_code == 302
    location = res.headers['Location']
    assert 'next=' in location and 'solve' in location


def test_login_form_keeps_next(client):
    body = client.get('/auth/login?next=/solve').get_data(as_text=True)
    assert 'next=/solve' in body or 'next=%2Fsolve' in body


def test_export_pdf_error_is_json(auth_client):
    run_id = auth_client.post(
        '/api/solve/grid', json={'coeffs': {'c1': 1, 'c2': 3}, 'h': 10}
    ).json['run_id']
    res = auth_client.post('/api/export/pdf', json={'run_id': run_id})
    assert res.status_code in (200, 503)
    if res.status_code == 503:
        assert 'error' in res.json


def test_login_allows_internal_redirect(client, app):
    with app.app_context():
        user = User(username='rediruser2')
        user.set_password('password')
        db.session.add(user)
        db.session.commit()

    res = client.post('/auth/login?next=/solve',
                      data={'username': 'rediruser2', 'password': 'password'})
    assert res.status_code == 302
    assert res.headers['Location'] == '/solve'
