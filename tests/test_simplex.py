"""Тесты симплекс-метода: модуль solver.simplex и HTTP-эндпоинт."""

import pytest

from solver.simplex import solve_simplex
from solver.utils import DEFAULT_CONSTRAINTS


def _default_coeffs(c1=1, c2=3):
    return {"c1": c1, "c2": c2, "constraints": DEFAULT_CONSTRAINTS}


def test_simplex_reaches_optimum():
    """Задача из курсового проекта: оптимум (800, 200), F = 1400."""
    res = solve_simplex(_default_coeffs())
    assert abs(res['best_point'][0] - 800) < 1e-6
    assert abs(res['best_point'][1] - 200) < 1e-6
    assert abs(res['best_value'] - 1400) < 1e-6


def test_simplex_trace_structure():
    """Трассировка содержит итерации с таблицами, базисом и pivot-данными."""
    res = solve_simplex(_default_coeffs())
    trace = res['trace']
    assert 'iterations' in trace
    assert 'final_tableau' in trace
    assert 'final_basis' in trace
    assert len(trace['iterations']) >= 1

    for it in trace['iterations']:
        assert 'tableau' in it
        assert 'basis' in it
        assert 'entering' in it
        assert 'leaving' in it
        assert 'variables' in it
        assert 'objective' in it
        assert len(it['tableau']) == 3
        assert len(it['tableau'][0]) == 5
        assert it['variables'] == ['x1', 'x2', 's1', 's2']

    assert len(trace['final_tableau']) == 3
    assert trace['final_basis'] == ['x1', 'x2']


def test_simplex_pivot_correctness():
    """На первой итерации входит x2 (наиболее отрицательный), выходит s2."""
    res = solve_simplex(_default_coeffs())
    first = res['trace']['iterations'][0]
    assert first['entering'] == 'x2'
    assert first['leaving'] == 's2'
    assert first['pivot_col'] == 1
    assert first['pivot_row'] == 1


def test_simplex_terminates_in_few_iterations():
    """Задача с двумя ограничениями решается за несколько пивотов."""
    res = solve_simplex(_default_coeffs())
    assert res['iterations'] <= 5


def test_simplex_unbounded():
    """Ограничения не сдерживают рост: задача неограничена -> исключение."""
    coeffs = {"c1": 1, "c2": 1, "constraints": [{"a1": 0, "a2": 0, "b": 10}]}
    with pytest.raises(ValueError):
        solve_simplex(coeffs)


def test_simplex_custom_constraints():
    """x1 + x2 <= 100, c1 = c2 = 1 -> оптимум (100, 0), F = 100."""
    coeffs = {"c1": 1, "c2": 1, "constraints": [{"a1": 1, "a2": 1, "b": 100}]}
    res = solve_simplex(coeffs)
    assert res['best_point'] == [100.0, 0.0]
    assert res['best_value'] == 100.0


def test_simplex_minimization():
    coeffs = {"c1": -1, "c2": -3, "objective": "min",
              "constraints": [{"a1": 1, "a2": 1, "b": 100}]}
    res = solve_simplex(coeffs)

    assert res['best_point'] == [0.0, 100.0]
    assert res['best_value'] == -300.0


def test_simplex_evaluations_equals_pivots():
    """Число вычислений равно числу пивотов и числу записей трассировки."""
    res = solve_simplex(_default_coeffs())
    assert res['evaluations'] == res['iterations']
    assert res['evaluations'] == len(res['trace']['iterations'])


def test_simplex_objective_is_non_decreasing():
    """Значение Z не убывает от итерации к итерации."""
    res = solve_simplex(_default_coeffs())
    zs = [it['objective'] for it in res['trace']['iterations']]
    zs.append(res['best_value'])
    for prev, cur in zip(zs, zs[1:]):
        assert cur >= prev - 1e-9


def test_simplex_general_constraints():
    """Работает с произвольным числом ограничений (три и более)."""
    coeffs = {
        "c1": 2, "c2": 3,
        "constraints": [
            {"a1": 1, "a2": 1, "b": 10},
            {"a1": 2, "a2": 1, "b": 16},
            {"a1": 0, "a2": 1, "b": 8},
        ],
    }
    res = solve_simplex(coeffs)
    assert res['best_point'] == [2.0, 8.0]
    assert res['best_value'] == 28.0
    assert len(res['trace']['iterations'][0]['tableau']) == 4
    assert len(res['trace']['iterations'][0]['variables']) == 5


def test_simplex_endpoint_requires_auth(client):
    res = client.post('/api/solve/simplex', json={'coeffs': {'c1': 1, 'c2': 3}})
    assert res.status_code == 401


def test_simplex_endpoint_success(auth_client):
    res = auth_client.post('/api/solve/simplex', json={'coeffs': {'c1': 1, 'c2': 3}})
    assert res.status_code == 200
    data = res.json
    assert 'run_id' in data
    assert data['result']['best_point'] == [800.0, 200.0]
    assert data['result']['best_value'] == 1400.0
    assert 'trace' in data['result']
    assert 'iterations' in data['result']['trace']


def test_simplex_endpoint_invalid_coeffs(auth_client):
    res = auth_client.post('/api/solve/simplex', json={'coeffs': {}})
    assert res.status_code == 400


def test_simplex_endpoint_saves_run(auth_client):
    """Запуск сохраняется в историю с методом simplex."""
    res = auth_client.post('/api/solve/simplex', json={'coeffs': {'c1': 1, 'c2': 3}})
    run_id = res.json['run_id']
    detail = auth_client.get(f'/api/history/{run_id}')
    assert detail.status_code == 200
    assert detail.json['method'] == 'simplex'
    assert len(detail.json['trace']['iterations']) >= 1


def test_simplex_export_csv_is_session_file(auth_client):
    """CSV для симплекс-метода содержит параметры сессии."""
    r = auth_client.post('/api/solve/simplex', json={'coeffs': {'c1': 1, 'c2': 3}}).json
    res = auth_client.get(f'/api/export/{r["run_id"]}.csv')
    assert res.status_code == 200
    text = res.data.decode('utf-8-sig')
    assert text.splitlines()[0] == 'section,field,index,value'
    assert 'meta,method,,simplex' in text
    assert 'task,c1,,1' in text


def test_simplex_export_json_removed(auth_client):
    """JSON-экспорт удалён из приложения."""
    r = auth_client.post('/api/solve/simplex', json={'coeffs': {'c1': 1, 'c2': 3}}).json
    res = auth_client.get(f'/api/export/{r["run_id"]}.json')
    assert res.status_code == 404
