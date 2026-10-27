import pytest
from solver.hooke_jeeves import solve_hooke

def test_sensitivity_equipment_10_changes_optimum():
    # delta_equip=-10 -> constraints[0]['b'] уменьшится
    coeffs = {"c1": 1, "c2": 1, "constraints": [{"a1": 0.02, "a2": 0.04, "b": 24}]}
    # Базовый оптимум для 24: x1=0, x2=600 (1*600=600) - нет, при c1=c2
    # Сделаем проще: протестируем, что изменение constraints меняет результат
    coeffs_modified = {"c1": 1, "c2": 1, "constraints": [{"a1": 0.02, "a2": 0.04, "b": 14}]}
    
    base_res = solve_hooke(coeffs, [0, 0], 10)
    mod_res = solve_hooke(coeffs_modified, [0, 0], 10)
    
    assert base_res['best_point'] != mod_res['best_point']
    assert mod_res['best_value'] < base_res['best_value']

def test_sensitivity_income_plus_10():
    # income влияет на c1, c2
    coeffs = {"c1": 1, "c2": 1, "constraints": [{"a1": 0.02, "a2": 0.04, "b": 24}]}
    coeffs_plus = {"c1": 1.1, "c2": 1.1, "constraints": [{"a1": 0.02, "a2": 0.04, "b": 24}]}
    
    base_res = solve_hooke(coeffs, [0, 0], 10)
    mod_res = solve_hooke(coeffs_plus, [0, 0], 10)
    
    assert abs(mod_res['best_value'] - base_res['best_value'] * 1.1) < 1.0
    assert abs(base_res['best_point'][0] - mod_res['best_point'][0]) < 1.0
    assert abs(base_res['best_point'][1] - mod_res['best_point'][1]) < 1.0

def test_sensitivity_simplex_equipment_10(auth_client):
    """Симплекс-метод точен: при delta_equip=-10% оптимум F ≈ 1466.67."""
    payload = {"method": "simplex", "delta_equip": -10, "delta_income": 0}
    res = auth_client.post('/api/sensitivity', json=payload)
    assert res.status_code == 200
    data = res.json
    # Точное решение ЛП, поэтому отклонение минимально.
    assert abs(data['modified']['F'] - 1466.67) < 0.1
    assert abs(data['base']['F'] - 1400.0) < 1e-6
    assert 'shadow_price_equipment' in data
