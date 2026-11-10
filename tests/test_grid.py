import pytest
from solver.grid import solve_grid

def test_grid_custom_constraints():
    coeffs = {"c1": 1.0, "c2": 3.0, "constraints": [{"a1": 1.0, "a2": 1.0, "b": 100.0}]}
    h = 1.0
    ranges = ((0, 100), (0, 100))
    result = solve_grid(coeffs, h, ranges)
    assert result['best_point'] == [0.0, 100.0]
    assert result['best_value'] == 300.0

def test_grid_minimization():
    coeffs = {"c1": -1.0, "c2": -3.0, "objective": "min",
              "constraints": [{"a1": 1.0, "a2": 1.0, "b": 100.0}]}
    result = solve_grid(coeffs, 1.0, ((0, 100), (0, 100)))

    assert result['best_point'] == [0.0, 100.0]
    assert result['best_value'] == -300.0


def test_grid_dynamic_range():
    from solver.utils import compute_ranges
    constraints = [{"a1": 0.02, "a2": 0.04, "b": 24}]
    ranges = compute_ranges(constraints)
    assert ranges['x1'][1] >= 24/0.02

    constraints_big = [{"a1": 0.02, "a2": 0.04, "b": 1000}]
    ranges_big = compute_ranges(constraints_big)
    assert ranges_big['x1'][1] > ranges['x1'][1]


def test_grid_trace_is_sampled_but_optimum_is_exact():
    coeffs = {"c1": 1.0, "c2": 1.0, "constraints": []}
    result = solve_grid(coeffs, 1.0, ((0, 200), (0, 200)))

    assert result['evaluations'] == 201 * 201
    assert result['best_point'] == [200.0, 200.0]
    assert result['best_value'] == 400.0
    assert len(result['trace']['all_points']) <= 5000
