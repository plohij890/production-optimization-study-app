"""Тесты текстового описания решения для PDF-отчёта."""

import pytest
from flask import render_template

from solver.report import build_report, format_number

COEFFS = {
    'c1': 1.0,
    'c2': 3.0,
    'constraints': [
        {'a1': 0.02, 'a2': 0.04, 'b': 24.0},
        {'a1': 0.1, 'a2': 0.4, 'b': 160.0},
    ],
}


def test_format_number():
    assert format_number(800.0) == '800'
    assert format_number(0.125) == '0.125'
    assert format_number(None) == '—'


def test_report_result_and_checks():
    report = build_report('simplex', COEFFS, [800, 200], 1400, {})

    assert report['method_title'] == 'Симплекс-метод'
    assert '800 корпусов усилителя' in report['result_text']
    assert '200 корпусов приёмника' in report['result_text']
    assert '1400' in report['result_text']

    assert len(report['checks']) == 2
    assert report['checks'][0]['usage'] == '24'
    assert 'дефицитный' in report['checks'][0]['summary']
    assert report['checks'][1]['usage'] == '160'
    assert 'Максимальный ежедневный доход' in report['conclusion_text']
    assert 'Ресурс 1' in report['conclusion_text']


def test_report_minimization_text():
    coeffs = dict(COEFFS)
    coeffs['objective'] = 'min'
    report = build_report('simplex', coeffs, [0, 100], -300, {})

    assert 'Минимальное значение целевой функции' in report['result_text']
    assert 'Минимальное значение целевой функции' in report['conclusion_text']
    assert report['objective'] == 'min'


def test_report_describes_method_settings():
    grid = build_report('grid', COEFFS, [800, 200], 1400, {'h': 10})
    hooke = build_report('hooke', COEFFS, [800, 200], 1400, {
        'x0': [0, 0], 'h0': 100, 'alpha': 0.5, 'eps': 0.001})

    assert 'шаг сетки h = 10' in grid['settings_text']
    assert 'начальная точка (0; 0)' in hooke['settings_text']
    assert 'eps = 0.001' in hooke['settings_text']
    assert 'Хука–Дживса' in hooke['method_title']


def test_report_sensitivity():
    report = build_report('simplex', COEFFS, [800, 200], 1400, {})
    sensitivity = report['sensitivity']

    assert sensitivity['base_F'] == pytest.approx(1400)
    assert sensitivity['equipment']['F_new'] == pytest.approx(1466.6667, rel=1e-4)
    assert sensitivity['equipment']['shadow_price'] == pytest.approx(
        27.7778, rel=1e-4)
    assert sensitivity['equipment']['allowed_cost_100'] == pytest.approx(
        6666.6667, rel=1e-4)
    assert sensitivity['income_plus']['F_new'] == pytest.approx(1540)
    assert sensitivity['income_minus']['F_new'] == pytest.approx(1260)


def test_report_sensitivity_is_none_without_constraints():
    coeffs = {'c1': 1.0, 'c2': 1.0, 'constraints': []}

    report = build_report('simplex', coeffs, [0, 0], 0, {})

    assert report['sensitivity'] is None


def test_pdf_template_renders(app):
    report = build_report('simplex', COEFFS, [800, 200], 1400, {})
    with app.app_context():
        html = render_template(
            'export_pdf.html',
            username='testuser',
            date='2026-01-01T00:00:00',
            coeffs=COEFFS,
            res_x1=800,
            res_x2=200,
            res_f=1400,
            report=report,
            trace=[],
            plot_base64=None,
        )

    assert 'Отчёт по решению задачи оптимизации' in html
    assert 'Симплекс-метод' in html
    assert '800.00' in html
    assert 'Теневая цена часа оборудования' in html
