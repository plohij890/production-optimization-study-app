"""Тесты доменного слоя: объекты задачи, ограничений и результатов."""

import pytest

from solver.domain import (
    DEFAULT_CONSTRAINTS,
    Constraint,
    GridParams,
    HookeParams,
    MathModel,
    Objective,
    OptimizationResult,
    OptimizationTask,
    default_constraints,
)

HUMAN = {
    "c1": 1.0,
    "c2": 3.0,
    "resources": [
        {"name": "время работы оборудования", "unit": "ч", "available": 24,
         "usage1": 0.02, "usage2": 0.04},
        {"name": "специальный материал", "unit": "кг", "available": 160,
         "usage1": 0.1, "usage2": 0.4},
    ],
}


def test_objective_parsing():
    assert Objective.parse(None) == 'max'
    assert Objective.parse(' MIN ') == 'min'
    assert Objective('max').sense == 1.0
    assert Objective('min').sense == -1.0
    assert Objective('min').is_minimization is True
    assert str(Objective('max')) == 'max'


def test_objective_rejects_unknown_direction():
    with pytest.raises(ValueError, match='Направление оптимизации'):
        Objective('both')


def test_constraint_behavior():
    constraint = Constraint(0.02, 0.04, 24, name='Время', unit='ч')

    assert constraint.usage(800, 200) == pytest.approx(24.0)
    assert constraint.slack(800, 200) == pytest.approx(0.0)
    assert constraint.is_satisfied(800, 200) is True
    assert constraint.is_satisfied(801, 200) is False
    assert constraint.to_dict() == {
        'a1': 0.02, 'a2': 0.04, 'b': 24, 'name': 'Время', 'unit': 'ч'}


def test_constraint_scaled_and_copy_do_not_mutate_source():
    constraint = Constraint(0.02, 0.04, 24)

    scaled = constraint.scaled(-10)
    copy = constraint.copy()

    assert scaled.a1 == pytest.approx(0.018)
    assert scaled.a2 == pytest.approx(0.036)
    assert scaled.b == 24
    assert scaled is not constraint
    assert copy.to_dict() == constraint.to_dict()
    assert copy is not constraint
    assert constraint.a1 == 0.02


def test_constraint_from_mapping_validation():
    with pytest.raises(ValueError, match='a1'):
        Constraint.from_mapping({'b': 1}, 1)
    with pytest.raises(ValueError, match='отрицательными'):
        Constraint.from_mapping({'a1': -1, 'a2': 0, 'b': 1}, 1)
    with pytest.raises(ValueError, match='отрицательным'):
        Constraint.from_mapping({'a1': 1, 'a2': 0, 'b': -1}, 1)
    with pytest.raises(ValueError, match='словарём'):
        Constraint.from_mapping([1, 2], 2)


def test_constraint_list_from_raw():
    constraints = Constraint.list_from_raw([{'a1': 1, 'a2': 2, 'b': 3}])
    assert len(constraints) == 1
    assert constraints[0].b == 3.0

    default = Constraint.list_from_raw(None)
    assert len(default) == 2

    with pytest.raises(ValueError, match='списком'):
        Constraint.list_from_raw('nope')


def test_default_constraints_are_independent_copies():
    changed = default_constraints()
    changed[0]['a1'] = 99

    assert default_constraints()[0]['a1'] == 0.02
    assert DEFAULT_CONSTRAINTS[0]['a1'] == 0.02


def test_task_from_raw_uses_defaults():
    task = OptimizationTask.from_raw({'c1': 1, 'c2': 3})

    assert task.c1 == 1.0
    assert task.c2 == 3.0
    assert task.objective.name == 'max'
    assert task.sense == 1.0
    assert task.is_minimization is False
    assert len(task.constraints) == 2

    data = task.to_dict()
    assert data['objective'] == 'max'
    assert data['constraints'][0]['b'] == 24


def test_task_from_raw_validation():
    with pytest.raises(ValueError, match='c1 и c2'):
        OptimizationTask.from_raw({})
    with pytest.raises(ValueError, match='конечным'):
        OptimizationTask.from_raw({'c1': float('inf'), 'c2': 1})
    with pytest.raises(ValueError, match='a1'):
        OptimizationTask.from_raw(
            {'c1': 1, 'c2': 2, 'constraints': [{'b': 10}]})


def test_task_from_human():
    task = OptimizationTask.from_human(HUMAN)

    assert [constraint.a1 for constraint in task.constraints] == [0.02, 0.1]
    assert task.constraints[0].name == 'время работы оборудования'
    assert task.constraints[0].unit == 'ч'
    assert task.to_dict()['c2'] == 3.0
    assert task.constraints_as_dicts()[1]['b'] == 160


def test_task_from_human_validation():
    with pytest.raises(ValueError, match='ресурс'):
        OptimizationTask.from_human({'c1': 1, 'c2': 3, 'resources': []})
    with pytest.raises(ValueError, match='не расходуется'):
        OptimizationTask.from_human({
            'c1': 1, 'c2': 3,
            'resources': [{'name': 'пустой', 'available': 10,
                           'usage1': 0, 'usage2': 0}],
        })
    with pytest.raises(ValueError, match='отрицательным'):
        OptimizationTask.from_human({'c1': -1, 'c2': 3, 'resources': []})


def test_task_behavior():
    task = OptimizationTask.from_raw({'c1': 1, 'c2': 3})

    assert task.objective_value(800, 200) == 1400
    assert task.is_feasible(800, 200) is True
    assert task.is_feasible(1000, 1000) is False
    assert task.is_feasible(-1, 0) is False


def test_task_sensitivity_scenarios_do_not_mutate_base():
    task = OptimizationTask.from_raw({'c1': 1, 'c2': 3})

    equipment = task.with_equipment_delta(-10)
    income = task.with_income_delta(10)

    assert equipment.constraints[0].a1 == pytest.approx(0.018)
    assert equipment.constraints[1].a1 == 0.1
    assert income.c1 == pytest.approx(1.1)
    assert income.c2 == pytest.approx(3.3)
    assert income.constraints[0].b == 24
    assert task.c1 == 1.0
    assert task.constraints[0].a1 == 0.02


def test_task_equipment_delta_requires_constraints():
    task = OptimizationTask.from_raw(
        {'c1': 1, 'c2': 1, 'constraints': []})
    with pytest.raises(ValueError, match='ограничение'):
        task.with_equipment_delta(-10)


def test_result_serialization_keeps_method_specific_fields():
    grid = OptimizationResult(
        best_point=[800, 200], best_value=1400.0, evaluations=4961,
        time_ms=1.0, feasible_count=2901, total_count=4961,
        trace={'all_points': [], 'best_history': []})
    assert set(grid.to_dict()) == {
        'best_point', 'best_value', 'evaluations', 'time_ms',
        'feasible_count', 'total_count', 'trace'}
    assert grid.x1 == 800
    assert grid.x2 == 200
    assert grid['best_value'] == 1400.0

    hooke = OptimizationResult(
        best_point=[1, 2], best_value=3.0, iterations=7, trace=[])
    assert set(hooke.to_dict()) == {
        'best_point', 'best_value', 'evaluations', 'time_ms',
        'iterations', 'trace'}


def test_result_from_dict():
    result = OptimizationResult.from_dict(
        {'best_point': [1, 2], 'best_value': 3.0, 'iterations': 2})

    assert result.best_point == [1, 2]
    assert result.best_value == 3.0
    assert result.iterations == 2
    assert result.evaluations == 0


def test_grid_params_validation_and_serialization():
    params = GridParams.from_raw({'h': 10}, default_constraints())
    h, ranges, compact = params.as_tuple()

    assert h == 10.0
    assert ranges == ((0.0, 1600.0), (0.0, 600.0))
    assert compact is True
    assert params.to_dict() == {'h': 10.0, 'ranges': ranges, 'compact': True}

    with pytest.raises(ValueError, match='Шаг h'):
        GridParams.from_raw({'h': -1})
    with pytest.raises(ValueError, match='Слишком мелкий шаг'):
        GridParams.from_raw({'h': 0.01}, default_constraints())
    with pytest.raises(ValueError, match='Начало диапазона'):
        GridParams.from_raw({'h': 1, 'ranges': [[10, 0], [0, 10]]})
    with pytest.raises(ValueError, match='диапазоны'):
        GridParams.from_raw({'h': 1, 'ranges': [[0, 'x'], [0, 10]]})


def test_hooke_params_validation_and_serialization():
    params = HookeParams.from_raw(
        {'x0': [1, 2], 'h0': 5, 'alpha': 0.4, 'eps': 0.01})

    assert params.as_tuple() == ([1.0, 2.0], 5.0, 0.4, 0.01)
    assert params.to_dict()['h0'] == 5.0

    with pytest.raises(ValueError, match='alpha'):
        HookeParams.from_raw({'alpha': 1.5})


def test_math_model_formatting():
    coeffs = OptimizationTask.from_human(HUMAN).to_dict()
    model = MathModel(coeffs)

    assert '\\to \\max' in model.to_latex()
    assert '0.02 x_1 + 0.04 x_2' in model.to_latex()
    assert 'x1, x2 >= 0' in model.to_text()
    assert 'время работы оборудования' in model.to_text()
    assert MathModel.format_number(800.0) == '800'
    assert MathModel.format_number(0.125) == '0.125'
