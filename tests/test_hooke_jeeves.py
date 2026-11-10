import pytest
from solver.hooke_jeeves import solve_hooke

def test_hooke_converges():
    coeffs = {'c1': 1, 'c2': 3}
    res = solve_hooke(coeffs, x0=[0, 0], h0=100)
    assert abs(res['best_point'][0] - 800) < 100
    assert abs(res['best_point'][1] - 200) < 100
    assert abs(res['best_value'] - 1400) < 100

def test_hooke_minimization():
    coeffs = {'c1': -1, 'c2': -3, 'objective': 'min',
              'constraints': [{'a1': 1, 'a2': 1, 'b': 100}]}
    res = solve_hooke(coeffs, x0=[0, 0], h0=50)

    assert abs(res['best_point'][0] - 0) < 1
    assert abs(res['best_point'][1] - 100) < 1
    assert abs(res['best_value'] - (-300)) < 1


def test_hooke_avoids_infeasible():
    coeffs = {'c1': 1, 'c2': 3}
    res = solve_hooke(coeffs, x0=[1000, 1000], h0=10)
    assert res['best_point'][0] + 2 * res['best_point'][1] <= 1200 * (1 + 1e-4)
    assert res['best_point'][0] + 4 * res['best_point'][1] <= 1600 * (1 + 1e-4)
    assert abs(res['best_point'][0] - 800) < 100
    assert abs(res['best_point'][1] - 200) < 100
