from solver.hooke_jeeves import solve_hooke


def test_sensitivity_equipment_changes_optimum():
    coeffs = {"c1": 1, "c2": 1, "constraints": [{"a1": 0.02, "a2": 0.04, "b": 24}]}
    coeffs_modified = {"c1": 1, "c2": 1, "constraints": [{"a1": 0.02, "a2": 0.04, "b": 14}]}

    base_res = solve_hooke(coeffs, [0, 0], 10)
    mod_res = solve_hooke(coeffs_modified, [0, 0], 10)

    assert base_res['best_point'] != mod_res['best_point']
    assert mod_res['best_value'] < base_res['best_value']


def test_sensitivity_income_plus_10():
    coeffs = {"c1": 1, "c2": 1, "constraints": [{"a1": 0.02, "a2": 0.04, "b": 24}]}
    coeffs_plus = {"c1": 1.1, "c2": 1.1, "constraints": [{"a1": 0.02, "a2": 0.04, "b": 24}]}

    base_res = solve_hooke(coeffs, [0, 0], 10)
    mod_res = solve_hooke(coeffs_plus, [0, 0], 10)

    assert abs(mod_res['best_value'] - base_res['best_value'] * 1.1) < 1.0
    assert abs(base_res['best_point'][0] - mod_res['best_point'][0]) < 1.0
    assert abs(base_res['best_point'][1] - mod_res['best_point'][1]) < 1.0


def test_sensitivity_api_uses_request_coeffs(auth_client):
    """Пересчёт идёт по переданной задаче, а не по встроенной."""
    payload = {
        "method": "simplex",
        "coeffs": {"c1": 2, "c2": 2, "constraints": [{"a1": 1, "a2": 1, "b": 100}]},
        "delta_equip": -10,
        "delta_income": 0,
    }
    res = auth_client.post('/api/sensitivity', json=payload)
    assert res.status_code == 200
    data = res.json

    assert abs(data['base']['F'] - 200.0) < 1e-6
    assert abs(data['base']['F'] - 1400.0) > 1.0
    assert data['shadow_price_capacity'] > 0


def test_sensitivity_api_simplex_equipment_10(auth_client):
    """Симплекс-метод точен: при delta_equip=-10% оптимум F ≈ 1466.67."""
    payload = {
        "method": "simplex",
        "coeffs": {"c1": 1, "c2": 3},
        "delta_equip": -10,
        "delta_income": 0,
    }
    res = auth_client.post('/api/sensitivity', json=payload)
    assert res.status_code == 200
    data = res.json

    assert abs(data['base']['F'] - 1400.0) < 1e-6
    assert abs(data['modified']['F'] - 1466.67) < 0.1
    assert abs(data['shadow_price_capacity'] - 27.78) < 0.1


def test_sensitivity_api_requires_coeffs(auth_client):
    res = auth_client.post('/api/sensitivity', json={"method": "simplex"})
    assert res.status_code == 400
    assert 'coeffs' in res.json['error']


def test_sensitivity_shadow_price_positive_for_slowdown(auth_client):
    payload = {
        "method": "simplex",
        "coeffs": {"c1": 1, "c2": 3},
        "delta_equip": 10,
        "delta_income": 0,
    }
    res = auth_client.post('/api/sensitivity', json=payload)
    assert res.status_code == 200
    data = res.json

    assert data['modified']['F'] < data['base']['F']
    assert data['shadow_price_capacity'] > 0


def test_sensitivity_payback_days(auth_client):
    payload = {
        "method": "simplex",
        "coeffs": {"c1": 1, "c2": 3},
        "delta_equip": -10,
        "delta_income": 0,
        "modernization_cost": 1000,
    }
    res = auth_client.post('/api/sensitivity', json=payload)
    assert res.status_code == 200
    data = res.json

    assert abs(data['payback_days'] - 1000 / data['additional_income_per_day']) < 1e-6
