"""Тесты CSV-файла сессии: сериализация, разбор и загрузка через API."""

import pytest

from solver.session_io import parse_session_csv, session_to_csv

COEFFS = {
    'c1': 1.0,
    'c2': 3.0,
    'objective': 'max',
    'constraints': [
        {'a1': 0.02, 'a2': 0.04, 'b': 24.0,
         'name': 'Время работы оборудования', 'unit': 'ч'},
        {'a1': 0.1, 'a2': 0.4, 'b': 160.0,
         'name': 'Специальный материал', 'unit': 'кг'},
    ],
}


def test_grid_session_round_trip():
    params = {'h': 10.0, 'ranges': [[0, 1200], [0, 400]], 'compact': False}
    text = session_to_csv('grid', COEFFS, params)

    method, coeffs, restored = parse_session_csv(text)

    assert method == 'grid'
    assert coeffs == COEFFS
    assert restored['h'] == pytest.approx(10.0)
    assert restored['ranges'] == [[0, 1200], [0, 400]]
    assert restored['compact'] is False


def test_hooke_session_round_trip():
    params = {'x0': [0.0, 0.0], 'h0': 100.0, 'alpha': 0.5, 'eps': 0.001}
    text = session_to_csv('hooke', COEFFS, params)

    method, coeffs, restored = parse_session_csv(text)

    assert method == 'hooke'
    assert coeffs == COEFFS
    assert restored['x0'] == [0.0, 0.0]
    assert restored['h0'] == pytest.approx(100.0)
    assert restored['alpha'] == pytest.approx(0.5)
    assert restored['eps'] == pytest.approx(0.001)


def test_simplex_session_round_trip():
    text = session_to_csv('simplex', COEFFS, None)

    method, coeffs, restored = parse_session_csv(text)

    assert method == 'simplex'
    assert coeffs == COEFFS
    assert restored == {}


def test_session_round_trip_minimization():
    coeffs = dict(COEFFS)
    coeffs['objective'] = 'min'
    text = session_to_csv('simplex', coeffs, None)

    method, restored, _ = parse_session_csv(text)

    assert method == 'simplex'
    assert restored['objective'] == 'min'


def test_session_keeps_empty_constraints():
    """Сессия без ограничений не должна подменяться ограничениями по умолчанию."""
    coeffs = {'c1': 2.0, 'c2': 5.0, 'constraints': []}
    text = session_to_csv('simplex', coeffs, {})

    _, restored, _ = parse_session_csv(text)

    assert restored['constraints'] == []


def test_session_header_is_case_insensitive():
    text = session_to_csv('simplex', COEFFS, {}).replace(
        'section,field,index,value', 'Section,Field,Index,Value')

    method, coeffs, _ = parse_session_csv(text)

    assert method == 'simplex'
    assert coeffs == COEFFS


def test_session_without_method_is_rejected():
    text = session_to_csv('simplex', COEFFS, {}).replace(
        'meta,method,,simplex', 'meta,method,,')

    with pytest.raises(ValueError):
        parse_session_csv(text)


def test_session_with_bad_header_is_rejected():
    with pytest.raises(ValueError):
        parse_session_csv('a,b,c\n1,2,3\n')


def test_session_with_incomplete_constraint_is_rejected():
    text = (
        'section,field,index,value\n'
        'meta,version,,1\n'
        'meta,method,,simplex\n'
        'task,c1,,1\n'
        'task,c2,,3\n'
        'constraint,a1,1,0.02\n'
        'constraint,b,1,24\n'
    )

    with pytest.raises(ValueError):
        parse_session_csv(text)


def test_session_with_bad_number_is_rejected():
    text = session_to_csv('grid', COEFFS, {'h': 10}).replace(
        'params,h,,10', 'params,h,,abc')

    with pytest.raises(ValueError):
        parse_session_csv(text)


def test_import_session_restores_grid_run(auth_client):
    solved = auth_client.post(
        '/api/solve/grid', json={'coeffs': {'c1': 1, 'c2': 3}, 'h': 10}).json
    csv_response = auth_client.get(f'/api/export/{solved["run_id"]}.csv')

    response = auth_client.post(
        '/api/session/import',
        json={'csv': csv_response.data.decode('utf-8-sig')},
    )

    assert response.status_code == 200
    data = response.json
    assert data['method'] == 'grid'
    assert data['id'] != solved['run_id']
    assert data['result_F'] == pytest.approx(solved['result']['best_value'])
    assert data['result_x1'] == pytest.approx(solved['result']['best_point'][0])
    assert data['result_x2'] == pytest.approx(solved['result']['best_point'][1])
    assert data['coeffs']['constraints'][0]['a1'] == pytest.approx(0.02)
    assert data['method_params']['h'] == pytest.approx(10)
    assert data['trace']


def test_import_session_restores_hooke_run(auth_client):
    solved = auth_client.post('/api/solve/hooke', json={
        'coeffs': {'c1': 1, 'c2': 3},
        'x0': [0, 0],
        'h0': 100,
    }).json
    csv_response = auth_client.get(f'/api/export/{solved["run_id"]}.csv')

    response = auth_client.post(
        '/api/session/import',
        json={'csv': csv_response.data.decode('utf-8-sig')},
    )

    assert response.status_code == 200
    data = response.json
    assert data['method'] == 'hooke'
    assert data['result_F'] == pytest.approx(solved['result']['best_value'])
    assert data['method_params']['h0'] == pytest.approx(100)


def test_import_session_rejects_garbage(auth_client):
    response = auth_client.post(
        '/api/session/import', json={'csv': 'not a session file'})

    assert response.status_code == 400
    assert 'error' in response.json


def test_import_session_requires_login(client):
    response = client.post(
        '/api/session/import', json={'csv': 'section,field,index,value\n'})

    assert response.status_code in (302, 401)
