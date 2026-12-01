"""Человекочитаемый анализ чувствительности и разделение PDF-отчётов."""

from flask import render_template

from extensions import db
from models import Run
from solver.report import build_report

COEFFS = {
    'c1': 1.0,
    'c2': 3.0,
    'constraints': [
        {'a1': 0.02, 'a2': 0.04, 'b': 24.0,
         'name': 'Время работы оборудования', 'unit': 'ч'},
        {'a1': 0.1, 'a2': 0.4, 'b': 160.0,
         'name': 'Специальный материал', 'unit': 'кг'},
    ],
}


def test_sensitivity_payload_has_human_readable_summary(auth_client):
    """Ответ анализа содержит связный вывод по изменению времени."""
    res = auth_client.post('/api/sensitivity', json={
        'method': 'simplex',
        'coeffs': {'c1': 1, 'c2': 3},
        'delta_equip': -10,
        'delta_income': 0,
        'modernization_cost': 5000,
    })
    assert res.status_code == 200
    data = res.get_json()

    assert data['base_run_id']
    summary = data['summary']
    assert 'уменьшилось на 10' in summary
    assert 'структура плана изменилась' in summary
    assert '1066.67' in summary and '133.33' in summary
    assert 'Теневая цена часа оборудования' in summary
    assert 'Допустимая стоимость модернизации' in summary
    assert 'окупится за 75' in summary
    assert 'Вывод:' in data['verdict']


def test_sensitivity_payload_keeps_plan_when_income_changes(auth_client):
    """При изменении только дохода структура плана не меняется."""
    res = auth_client.post('/api/sensitivity', json={
        'method': 'simplex',
        'coeffs': {'c1': 1, 'c2': 3},
        'delta_equip': 0,
        'delta_income': -10,
    })
    assert res.status_code == 200
    data = res.get_json()

    summary = data['summary']
    assert 'Доход от продажи каждого изделия уменьшился на 10' in summary
    assert 'структура плана не изменилась' in summary
    assert '1260' in summary
    assert 'устойчив' in data['verdict']


def test_sensitivity_records_exportable_base_run(auth_client):
    """Базовое решение сохраняется, чтобы его можно было выгрузить."""
    res = auth_client.post('/api/sensitivity', json={
        'method': 'simplex',
        'coeffs': {'c1': 1, 'c2': 3},
        'delta_equip': -10,
        'delta_income': 0,
    })
    assert res.status_code == 200
    run_id = res.get_json()['base_run_id']

    assert Run.query.count() == 1
    run = db.session.get(Run, run_id)
    assert run.result_F == 1400.0

    csv = auth_client.get(f'/api/export/{run_id}.csv')
    assert csv.status_code == 200
    assert csv.headers['Content-Type'] == 'text/csv; charset=utf-8'


def test_pdf_report_sensitivity_can_be_disabled(app):
    """Отчёт из решателя не содержит раздел анализа чувствительности."""
    with app.app_context():
        base = build_report('simplex', COEFFS, [800, 200], 1400, {},
                            include_sensitivity=False)
        full = build_report('simplex', COEFFS, [800, 200], 1400, {},
                            include_sensitivity=True)

        assert base['show_sensitivity'] is False
        assert base['sensitivity'] is None
        assert full['show_sensitivity'] is True
        assert full['sensitivity']['equipment']['text']

        hide_html = render_template(
            'export_pdf.html', username='u', date='d', coeffs=COEFFS,
            res_x1=800, res_x2=200, res_f=1400, report=base, trace=[],
            plot_base64=None)
        show_html = render_template(
            'export_pdf.html', username='u', date='d', coeffs=COEFFS,
            res_x1=800, res_x2=200, res_f=1400, report=full, trace=[],
            plot_base64=None)

    assert 'Анализ чувствительности' not in hide_html
    assert 'Теневая цена часа оборудования' not in hide_html
    assert '6. Вывод' in hide_html
    assert 'Ход вычислений' not in hide_html
    assert '(x1)' not in hide_html
    assert '0.02 ч' in hide_html and '160 кг' in hide_html
    assert 'Время работы оборудования' in hide_html
    assert 'Специальный материал' in hide_html

    assert '6. Анализ чувствительности' not in show_html
    assert 'Теневая цена часа оборудования' in show_html
    assert 'структура плана изменилась' in show_html
    assert '6. Вывод' in show_html
    assert 'Ход вычислений' not in show_html


def test_pdf_route_accepts_sensitivity_flag(auth_client):
    """Маршрут PDF принимает флаг и параметры анализа."""
    solved = auth_client.post('/api/solve/grid', json={
        'coeffs': {'c1': 1, 'c2': 3}, 'h': 10}).get_json()

    plain = auth_client.post('/api/export/pdf', json={
        'run_id': solved['run_id']})
    assert plain.status_code == 200
    assert plain.data.startswith(b'%PDF-')

    analysed = auth_client.post('/api/export/pdf', json={
        'run_id': solved['run_id'],
        'include_sensitivity': True,
        'delta_equip': -10,
        'delta_income': 10,
        'modernization_cost': 5000,
    })
    assert analysed.status_code == 200
    assert analysed.data.startswith(b'%PDF-')


def test_analysis_page_has_import_and_export(auth_client):
    """Вкладка анализа содержит импорт сессии и кнопки выгрузки."""
    page = auth_client.get('/analysis').get_data(as_text=True)

    assert 'analysis-session-file' in page
    assert 'analysis-export-buttons' in page
    assert 'Сохранить сессию (CSV)' in page
    assert 'Скачать график (PNG)' in page
    assert 'Скачать отчёт (PDF)' in page
    assert 'Изменение дохода от продажи каждого изделия' in page
