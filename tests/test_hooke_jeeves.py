import pytest
from solver.hooke_jeeves import solve_hooke

def test_hooke_converges():
    coeffs = {'c1': 1, 'c2': 3}
    res = solve_hooke(coeffs, x0=[0, 0], h0=100)
    # Ожидаемый оптимум (800, 200)
    assert abs(res['best_point'][0] - 800) < 100
    assert abs(res['best_point'][1] - 200) < 100
    assert abs(res['best_value'] - 1400) < 100

def test_hooke_avoids_infeasible():
    coeffs = {'c1': 1, 'c2': 3}
    res = solve_hooke(coeffs, x0=[1000, 1000], h0=10)
    # Метод Хука-Дживса со штрафом может давать отклонение от границы
    # порядка 1e-6, поэтому используем относительный допуск 1e-4 (0.01%).
    # 0.02*x1 + 0.04*x2 <= 24  =>  x1 + 2*x2 <= 1200
    # 0.1*x1 + 0.4*x2 <= 160    =>  x1 + 4*x2 <= 1600
    assert res['best_point'][0] + 2 * res['best_point'][1] <= 1200 * (1 + 1e-4)
    assert res['best_point'][0] + 4 * res['best_point'][1] <= 1600 * (1 + 1e-4)
    # Дополнительно: должен сойтись к окрестности оптимума
    assert abs(res['best_point'][0] - 800) < 100
    assert abs(res['best_point'][1] - 200) < 100
