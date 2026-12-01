"""Тесты сервисного слоя и объектной модели хранения."""

import pytest
from werkzeug.exceptions import NotFound

from extensions import db
from models import Run, SensitivityResult, User
from solver.domain import OptimizationTask
from solver.services import (
    HistoryService,
    ModelService,
    OptimizationService,
    ReportService,
    SensitivityService,
    SessionService,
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


def make_user(username='service-user'):
    """Создаёт пользователя для тестов сервисов."""
    user = User.create(username, 'password')
    db.session.add(user)
    db.session.commit()
    return user


def solve(task=None, method='grid', data=None):
    """Решает задачу через сервис и возвращает результат с параметрами."""
    optimizer = OptimizationService()
    task = task or OptimizationTask.from_raw({'c1': 1, 'c2': 3})
    return optimizer.run(method, task, data or {'h': 10})


def test_user_object_helpers(app):
    user = User.create('auth-user', 'secret')
    db.session.add(user)
    db.session.commit()

    assert User.authenticate('auth-user', 'secret') is user
    assert User.authenticate('auth-user', 'wrong') is None
    assert User.authenticate('missing-user', 'secret') is None


def test_run_model_builds_from_domain_objects(app):
    user = make_user('run-user')
    task = OptimizationTask.from_raw({'c1': 1, 'c2': 3})
    result, params = solve(task, 'grid', {'h': 10})

    run = Run.from_result(user.id, 'grid', task, result, params)
    db.session.add(run)
    db.session.commit()

    assert run.id is not None
    assert run.result_F == pytest.approx(1400.0)
    assert run.get_coeffs()['c1'] == 1.0
    assert run.get_params()['h'] == 10.0
    assert run.to_task().to_dict() == task.to_dict()
    assert run.to_result().best_value == result.best_value


def test_history_service_records_and_paginates(app):
    optimizer = OptimizationService()
    history = HistoryService()
    user = make_user('history-user')
    task = OptimizationTask.from_raw({'c1': 1, 'c2': 3})

    for method, data in (('grid', {'h': 10}),
                         ('hooke', {'x0': [0, 0], 'h0': 100}),
                         ('simplex', {})):
        result, params = optimizer.run(method, task, data)
        history.record(user, method, task, result, params)
    history.commit()

    page = history.paginate(user, offset=0, limit=2)
    assert page['total'] == 3
    assert page['offset'] == 0
    assert page['limit'] == 2
    assert len(page['runs']) == 2
    assert page['has_more'] is True

    second_page = history.paginate(user, offset=2, limit=2)
    assert len(second_page['runs']) == 1
    assert second_page['has_more'] is False

    methods = {run['method'] for run in history.paginate(user)['runs']}
    assert methods == {'grid', 'hooke', 'simplex'}


def test_history_service_ownership_and_delete(app):
    optimizer = OptimizationService()
    history = HistoryService()
    owner = make_user('owner-user')
    stranger = make_user('stranger-user')
    task = OptimizationTask.from_raw({'c1': 1, 'c2': 3})
    result, params = optimizer.run('simplex', task)

    run = history.record(owner, 'simplex', task, result, params)
    history.commit()

    assert history.get_own(owner, run.id).id == run.id
    assert history.get_own(stranger, run.id) is None
    assert history.delete(stranger, run.id) is False
    assert history.delete(owner, run.id) is True
    assert history.paginate(owner)['total'] == 0


def test_history_service_missing_run_raises_404(app):
    history = HistoryService()
    user = make_user('missing-user')

    with pytest.raises(NotFound):
        history.get_own(user, 999999)


def test_sensitivity_service_analyzes_and_records(app):
    optimizer = OptimizationService()
    history = HistoryService()
    service = SensitivityService(optimizer, history)
    user = make_user('sensitivity-user')

    payload = service.analyze(
        user, 'simplex', {'coeffs': {'c1': 1, 'c2': 3}}, -10, 0)

    assert payload['base']['F'] == pytest.approx(1400.0)
    assert payload['modified']['F'] == pytest.approx(1466.6667, rel=1e-4)
    assert payload['deltas']['delta_F_abs'] > 0
    assert payload['shadow_price_capacity'] == pytest.approx(27.7778, rel=1e-4)
    assert payload['objective'] == 'max'
    assert SensitivityResult.query.count() == 1

    recent = history.recent_sensitivity(user)
    assert len(recent) == 1
    assert recent[0]['new_method'] == 'simplex'


def test_sensitivity_service_uses_saved_run_as_base(app):
    optimizer = OptimizationService()
    history = HistoryService()
    service = SensitivityService(optimizer, history)
    user = make_user('saved-base-user')
    task = OptimizationTask.from_raw({'c1': 1, 'c2': 3})
    result, params = optimizer.run('grid', task, {'h': 10})
    run = history.record(user, 'grid', task, result, params)
    history.commit()

    payload = service.analyze(
        user, 'grid', {'base_run_id': run.id}, -10, 0)

    assert payload['base']['F'] == pytest.approx(1400.0)
    assert payload['modified']['F'] > payload['base']['F']


def test_sensitivity_service_missing_coeffs_is_rejected(app):
    service = SensitivityService()
    user = make_user('no-coeffs-user')

    with pytest.raises(ValueError, match='coeffs'):
        service.analyze(user, 'simplex', {}, 0, 0)


def test_sensitivity_service_forbidden_run_returns_none(app):
    optimizer = OptimizationService()
    history = HistoryService()
    service = SensitivityService(optimizer, history)
    owner = make_user('sens-owner')
    stranger = make_user('sens-stranger')
    task = OptimizationTask.from_raw({'c1': 1, 'c2': 3})
    result, params = optimizer.run('simplex', task)
    run = history.record(owner, 'simplex', task, result, params)
    history.commit()

    assert service.analyze(
        stranger, 'simplex', {'base_run_id': run.id}, 0, 0) is None


def test_session_service_round_trip():
    service = SessionService()
    task = OptimizationTask.from_raw({'c1': 1, 'c2': 3})
    params = {'h': 10, 'ranges': ((0, 1200), (0, 400)), 'compact': True}

    text = service.export('grid', task, params)
    method, restored, restored_params = service.load(text)

    assert method == 'grid'
    assert restored.to_dict() == task.to_dict()
    assert restored_params['h'] == 10.0
    assert restored_params['ranges'] == [[0, 1200], [0, 400]]


def test_session_service_exports_saved_run(app):
    service = SessionService()
    user = make_user('session-user')
    task = OptimizationTask.from_raw({'c1': 1, 'c2': 3})
    result, params = solve(task, 'hooke', {'x0': [0, 0], 'h0': 100})
    run = Run.from_result(user.id, 'hooke', task, result, params)
    db.session.add(run)
    db.session.commit()

    text = service.export_from_run(run)

    assert 'meta,method,,hooke' in text
    assert 'params,h0,,100.0' in text


def test_model_service_builds_all_views():
    payload = ModelService().build(HUMAN)

    assert payload['coeffs']['c1'] == 1.0
    assert len(payload['coeffs']['constraints']) == 2
    assert '\\to \\max' in payload['latex']
    assert 'x1, x2 >= 0' in payload['model_text']
    assert 'специальный материал' in payload['model_text']


def test_report_service_builds_report_for_run(app):
    service = ReportService()
    user = make_user('report-user')
    task = OptimizationTask.from_raw({'c1': 1, 'c2': 3})
    result, params = solve(task, 'simplex', {})
    run = Run.from_result(user.id, 'simplex', task, result, params)
    db.session.add(run)
    db.session.commit()

    report = service.build(run)

    assert report['method_title'] == 'Симплекс-метод'
    assert '800 корпусов усилителя' in report['result_text']
    assert len(report['checks']) == 2
    assert report['sensitivity']['base_F'] == pytest.approx(1400.0)
    assert service.trace_rows(run)


def test_application_factory_creates_app_with_config():
    from app import ApplicationFactory, create_app
    from config import TestingConfig

    app = ApplicationFactory(TestingConfig).create()

    assert app.config['TESTING'] is True
    assert app.config['SQLALCHEMY_DATABASE_URI'] == 'sqlite:///:memory:'
    assert create_app(TestingConfig).name == 'app'
