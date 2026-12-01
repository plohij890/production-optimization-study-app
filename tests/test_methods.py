"""Тесты стратегий методов и сервиса решения задач."""

import pytest

from solver.domain import OptimizationTask
from solver.methods import (
    GridMethod,
    HookeJeevesMethod,
    MethodRegistry,
    OptimizationMethod,
    SimplexMethod,
    default_registry,
)
from solver.services.optimization import OptimizationService

HUMAN = {
    "c1": 1.0,
    "c2": 3.0,
    "resources": [
        {"name": "время работы оборудования", "unit": "ч", "available": 24,
         "usage1": 0.02, "usage2": 0.04},
    ],
}


def test_registry_contains_all_methods():
    registry = default_registry()

    assert registry.names == ('grid', 'hooke', 'simplex')
    assert 'grid' in registry
    assert 'nope' not in registry
    assert len(registry) == 3
    assert registry.get('simplex').name == 'simplex'
    assert registry.get('simplex').evaluations_kind == 'пивоты'


def test_registry_rejects_unknown_method():
    with pytest.raises(ValueError, match='Неизвестный метод оптимизации'):
        default_registry().get('nope')


def test_methods_implement_common_interface():
    for method in default_registry():
        assert isinstance(method, OptimizationMethod)
        assert method.name
        assert method.evaluations_kind


def test_custom_registry_registration():
    registry = MethodRegistry()
    registry.register(SimplexMethod())

    assert registry.names == ('simplex',)
    assert isinstance(registry.get('simplex'), SimplexMethod)


def test_grid_method_accepts_flat_and_nested_params():
    task = OptimizationTask.from_raw({'c1': 1, 'c2': 3})

    flat_result, flat_params = GridMethod().solve(task, {'h': 10}, flat=True)
    nested_result, nested_params = GridMethod().solve(
        task, {'grid_params': {'h': 10}})

    assert flat_result.best_point == [800.0, 200.0]
    assert flat_result.best_value == 1400.0
    assert flat_params['h'] == 10.0
    assert nested_result.best_value == flat_result.best_value
    assert nested_params == flat_params


def test_grid_method_validates_step():
    task = OptimizationTask.from_raw({'c1': 1, 'c2': 3})

    with pytest.raises(ValueError, match='Шаг h'):
        GridMethod().solve(task, {'h': 0}, flat=True)


def test_hooke_method_solves_and_returns_params():
    task = OptimizationTask.from_raw({'c1': 1, 'c2': 3})

    result, params = HookeJeevesMethod().solve(
        task, {'x0': [0, 0], 'h0': 100}, flat=True)

    assert abs(result.x1 - 800) < 100
    assert abs(result.x2 - 200) < 100
    assert params['h0'] == 100.0
    assert params['x0'] == [0.0, 0.0]


def test_hooke_method_validates_alpha():
    task = OptimizationTask.from_raw({'c1': 1, 'c2': 3})

    with pytest.raises(ValueError, match='alpha'):
        HookeJeevesMethod().solve(task, {'alpha': 2}, flat=True)


def test_simplex_method_has_no_own_params():
    task = OptimizationTask.from_raw({'c1': 1, 'c2': 3})

    result, params = SimplexMethod().solve(task)

    assert result.best_point == [800.0, 200.0]
    assert result.best_value == 1400.0
    assert params == {}


def test_service_exposes_methods_in_order():
    service = OptimizationService()

    assert service.methods == ('grid', 'hooke', 'simplex')
    assert service.select([]) == ['grid', 'hooke', 'simplex']
    assert service.select(['simplex', 'nope']) == ['simplex']


def test_service_resolves_human_and_expert_input():
    service = OptimizationService()

    human_task = service.resolve_task({'human': HUMAN})
    expert_task = service.resolve_task({'coeffs': {'c1': 1, 'c2': 3}})

    assert human_task.c1 == 1.0
    assert len(human_task.constraints) == 1
    assert len(expert_task.constraints) == 2

    with pytest.raises(ValueError, match='c1 и c2'):
        service.resolve_task({'coeffs': {}})


def test_service_runs_method_with_dict_task():
    service = OptimizationService()

    result, params = service.run('simplex', {'c1': 1, 'c2': 3})

    assert result.best_value == 1400.0
    assert params == {}


def test_service_rejects_unknown_method():
    service = OptimizationService()

    with pytest.raises(ValueError, match='Неизвестный метод'):
        service.run('nope', OptimizationTask.from_raw({'c1': 1, 'c2': 3}))


def test_service_compare_builds_summaries_and_deviations():
    service = OptimizationService()
    task = OptimizationTask.from_raw({'c1': 1, 'c2': 3})

    comparison, summaries, results, params = service.compare(task, {
        'grid_params': {'h': 10},
        'hooke_params': {'x0': [0, 0], 'h0': 100},
    })

    assert set(results) == {'grid', 'hooke', 'simplex'}
    assert set(params) == {'grid', 'hooke', 'simplex'}
    assert comparison['reference']['F'] == 1400.0
    assert comparison['reference']['method'] == 'simplex'
    assert comparison['coeffs']['c1'] == 1.0

    for method in results:
        assert comparison[f'{method}_vs_reference'] == comparison[method]
        assert comparison[method]['deviation_F_abs'] >= 0

    assert summaries['grid']['evaluations_kind'] == 'узлы сетки'
    assert summaries['hooke']['evaluations_kind'] == 'пробы'
    assert summaries['simplex']['evaluations_kind'] == 'пивоты'
    assert summaries['simplex']['F'] == 1400.0


def test_service_compare_respects_selected_methods():
    service = OptimizationService()
    task = OptimizationTask.from_raw({'c1': 1, 'c2': 3})

    comparison, summaries, results, _ = service.compare(
        task, methods=['simplex'])

    assert set(results) == {'simplex'}
    assert set(summaries) == {'simplex'}
    assert 'grid_vs_reference' not in comparison


def test_service_deviations_use_relative_and_absolute_errors():
    deviations = OptimizationService.deviations(
        {'F': 1300.0, 'x1': 700.0, 'x2': 200.0},
        {'F': 1400.0, 'x1': 800.0, 'x2': 200.0})

    assert deviations['deviation_F_abs'] == pytest.approx(100.0)
    assert deviations['deviation_F_rel'] == pytest.approx(100 / 1400 * 100)
    assert deviations['deviation_x1'] == pytest.approx(100.0)
    assert deviations['deviation_x2'] == pytest.approx(0.0)
