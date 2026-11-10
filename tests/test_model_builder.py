"""Тесты построения модели из «человеческого» ввода."""

import pytest

from solver.model_builder import build_coeffs_from_human, build_latex, build_model_text


HUMAN = {
    "product1_name": "усилитель",
    "product2_name": "приёмник",
    "c1": 1.0,
    "c2": 3.0,
    "resources": [
        {"name": "время работы оборудования", "unit": "ч", "available": 24,
         "usage1": 0.02, "usage2": 0.04},
        {"name": "специальный материал", "unit": "кг", "available": 160,
         "usage1": 0.1, "usage2": 0.4},
    ],
}


def test_build_basic():
    coeffs = build_coeffs_from_human(HUMAN)
    assert coeffs['c1'] == 1.0
    assert coeffs['c2'] == 3.0
    assert len(coeffs['constraints']) == 2
    first = coeffs['constraints'][0]
    assert first['a1'] == 0.02
    assert first['a2'] == 0.04
    assert first['b'] == 24
    assert first['name'] == 'время работы оборудования'
    assert first['unit'] == 'ч'
    second = coeffs['constraints'][1]
    assert second['a1'] == 0.1
    assert second['a2'] == 0.4
    assert second['b'] == 160


def test_build_validates_numbers():
    bad = dict(HUMAN)
    bad['c1'] = -1
    with pytest.raises(ValueError):
        build_coeffs_from_human(bad)

    bad2 = dict(HUMAN)
    bad2['c2'] = 'abc'
    with pytest.raises(ValueError):
        build_coeffs_from_human(bad2)


def test_build_no_resources():
    with pytest.raises(ValueError):
        build_coeffs_from_human({'c1': 1, 'c2': 3, 'resources': []})


def test_build_rejects_zero_usage():
    data = {
        "c1": 1, "c2": 3,
        "resources": [{"name": "пустой", "available": 10, "usage1": 0, "usage2": 0}],
    }
    with pytest.raises(ValueError):
        build_coeffs_from_human(data)


def test_build_latex():
    coeffs = build_coeffs_from_human(HUMAN)
    latex = build_latex(coeffs)
    assert 'F = 1' in latex
    assert '0.02' in latex
    assert '24' in latex
    assert '\\to \\max' in latex
    assert 'x1, x2 >= 0' in build_model_text(coeffs)


def test_build_minimization_direction():
    data = dict(HUMAN)
    data['objective'] = 'min'
    coeffs = build_coeffs_from_human(data)

    assert coeffs['objective'] == 'min'
    assert '\\to \\min' in build_latex(coeffs)
    assert '-> min' in build_model_text(coeffs)


def test_endpoint_build(auth_client):
    res = auth_client.post('/api/model/build', json=HUMAN)
    assert res.status_code == 200
    assert 'coeffs' in res.json
    assert 'latex' in res.json
    assert 'model_text' in res.json
    assert res.json['coeffs']['c1'] == 1.0
    assert res.json['coeffs']['c2'] == 3.0
    assert len(res.json['coeffs']['constraints']) == 2


def test_endpoint_build_requires_auth(client):
    res = client.post('/api/model/build', json=HUMAN)
    assert res.status_code == 401


def test_solve_accepts_human(auth_client):
    res = auth_client.post('/api/solve/grid', json={'human': HUMAN, 'h': 10})
    assert res.status_code == 200
    assert res.json['result']['best_point'] == [800.0, 200.0]
    assert res.json['result']['best_value'] == 1400.0
