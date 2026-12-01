"""REST API: решение задач, сравнение методов, история и экспорт результатов.

Маршруты остаются тонкими: они разбирают запрос, вызывают сервисы из
`solver.services` и отдают готовый JSON.
"""

from datetime import datetime, timezone

from flask import Blueprint, Response, jsonify, render_template, request
from flask_login import current_user, login_required

from solver.domain.task import OptimizationTask
from solver.services import (
    HistoryService,
    ModelService,
    OptimizationService,
    ReportService,
    SensitivityService,
    SessionService,
)

try:
    from weasyprint import HTML
except Exception:
    HTML = None

api_bp = Blueprint('api', __name__, url_prefix='/api')

optimizer = OptimizationService()
history_service = HistoryService()
sensitivity_service = SensitivityService(optimizer, history_service)
model_service = ModelService()
session_service = SessionService()
report_service = ReportService()


@api_bp.errorhandler(ValueError)
def handle_value_error(error):
    """Возвращает ошибку валидации в формате JSON."""
    return jsonify({"error": str(error)}), 400


@api_bp.errorhandler(404)
def handle_404(error):
    """Возвращает ошибку «не найдено» в формате JSON."""
    return jsonify({"error": "Не найдено"}), 404


@api_bp.errorhandler(403)
def handle_403(error):
    """Возвращает ошибку доступа в формате JSON."""
    return jsonify({"error": "Доступ запрещён"}), 403


def request_number(data, key, default=0.0):
    """Берёт числовое поле из JSON, подставляя значение по умолчанию."""
    value = data.get(key, default)
    if value is None or value == '':
        return default
    try:
        return float(value)
    except (TypeError, ValueError):
        raise ValueError(f"Поле «{key}» должно быть числом") from None


@api_bp.route('/sensitivity', methods=['POST'])
@login_required
def sensitivity_api():
    """Пересчитывает задачу при изменении расхода ресурса или дохода.

    Требует либо сохранённый запуск (base_run_id), либо коэффициенты (coeffs).
    """
    data = request.get_json() or {}
    method = data.get('method', 'grid')
    delta_equip = request_number(data, 'delta_equip')
    delta_income = request_number(data, 'delta_income')

    payload = sensitivity_service.analyze(
        current_user, method, data, delta_equip, delta_income)
    if payload is None:
        return jsonify({"error": "Доступ запрещён"}), 403
    return jsonify(payload)


@api_bp.route('/sensitivity/history', methods=['GET'])
@login_required
def sensitivity_history():
    """Возвращает последние результаты анализа чувствительности пользователя."""
    return jsonify({"results": history_service.recent_sensitivity(current_user)})


@api_bp.route('/solve/grid', methods=['POST'])
@login_required
def solve_grid_api():
    """Решает задачу методом сетки и сохраняет запуск."""
    data = request.get_json() or {}
    task = optimizer.resolve_task(data)
    result, params = optimizer.run('grid', task, data, flat=True)
    run = history_service.record(current_user, 'grid', task, result, params)
    history_service.commit()
    return jsonify({"run_id": run.id, "result": result.to_dict()}), 200


@api_bp.route('/solve/hooke', methods=['POST'])
@login_required
def solve_hooke_api():
    """Решает задачу методом Хука-Дживса и сохраняет запуск."""
    data = request.get_json() or {}
    task = optimizer.resolve_task(data)
    result, params = optimizer.run('hooke', task, data, flat=True)
    run = history_service.record(current_user, 'hooke', task, result, params)
    history_service.commit()
    return jsonify({"run_id": run.id, "result": result.to_dict()}), 200


@api_bp.route('/solve/simplex', methods=['POST'])
@login_required
def solve_simplex_api():
    """Решает задачу симплекс-методом и сохраняет запуск."""
    data = request.get_json() or {}
    task = optimizer.resolve_task(data)
    result, params = optimizer.run('simplex', task, data)
    run = history_service.record(current_user, 'simplex', task, result, params)
    history_service.commit()
    return jsonify({"run_id": run.id, "result": result.to_dict()}), 200


@api_bp.route('/model/build', methods=['POST'])
@login_required
def build_model_api():
    """Строит математическую модель из «человеческого» ввода."""
    data = request.get_json() or {}
    return jsonify(model_service.build(data)), 200


@api_bp.route('/compare', methods=['POST'])
@login_required
def compare_api():
    """Считает выбранные методы и сравнивает их с точным решением симплекса."""
    data = request.get_json() or {}
    task = OptimizationTask.from_raw(data.get('coeffs', {}))

    comparison, summaries, results, params = optimizer.compare(task, data)

    runs = {}
    for method, result in results.items():
        runs[method] = history_service.record(
            current_user, method, task, result, params[method])
    history_service.commit()
    for method, run in runs.items():
        summaries[method]['run_id'] = run.id

    payload = {'comparison': comparison}
    payload.update(summaries)
    return jsonify(payload)


@api_bp.route('/history', methods=['GET'])
@login_required
def get_history():
    """Возвращает историю запусков пользователя с постраничной выдачей."""
    try:
        offset = max(0, int(request.args.get('offset', 0)))
    except (TypeError, ValueError):
        offset = 0
    try:
        limit = int(request.args.get('limit', 5))
    except (TypeError, ValueError):
        limit = 5
    limit = max(1, min(limit, 100))

    return jsonify(history_service.paginate(current_user, offset, limit))


@api_bp.route('/history/<int:run_id>', methods=['GET'])
@login_required
def get_run(run_id):
    """Возвращает полные данные запуска пользователя."""
    run = history_service.get_own(current_user, run_id)
    if run is None:
        return jsonify({"error": "Доступ запрещён"}), 403
    return jsonify({
        "id": run.id,
        "method": run.method,
        "result_x1": run.result_x1,
        "result_x2": run.result_x2,
        "result_F": run.result_F,
        "coeffs": run.get_coeffs(),
        "method_params": run.get_params(),
        "trace": run.get_trace(),
        "created_at": run.created_at.isoformat(),
    })


@api_bp.route('/history/<int:run_id>/load', methods=['POST'])
@login_required
def load_run(run_id):
    """Возвращает параметры запуска для повторного использования в решателе."""
    run = history_service.get_own(current_user, run_id)
    if run is None:
        return jsonify({"error": "Доступ запрещён"}), 403
    return jsonify({
        "id": run.id,
        "method": run.method,
        "coeffs": run.get_coeffs(),
        "method_params": run.get_params(),
        "result_x1": run.result_x1,
        "result_x2": run.result_x2,
        "result_F": run.result_F,
        "trace": run.get_trace(),
    })


@api_bp.route('/history/<int:run_id>', methods=['DELETE'])
@login_required
def delete_run(run_id):
    """Удаляет запуск пользователя."""
    if not history_service.delete(current_user, run_id):
        return jsonify({"error": "Доступ запрещён"}), 403
    return '', 204


@api_bp.route('/export/pdf', methods=['POST'])
@login_required
def export_pdf():
    """Формирует PDF-отчёт по сохранённому запуску."""
    if HTML is None:
        return jsonify({"error": "PDF недоступен: WeasyPrint не установлен"}), 503
    payload = request.get_json() or {}
    run_id = payload.get('run_id')
    if not run_id:
        raise ValueError("run_id обязателен")

    include_sensitivity = bool(payload.get('include_sensitivity'))
    delta_equip = request_number(payload, 'delta_equip', -10.0)
    delta_income = None
    if payload.get('delta_income') not in (None, ''):
        delta_income = request_number(payload, 'delta_income', 0.0)
    modernization_cost = None
    if payload.get('modernization_cost') not in (None, ''):
        modernization_cost = request_number(
            payload, 'modernization_cost', 0.0)

    run = history_service.get_own(current_user, run_id)
    if run is None:
        return jsonify({"error": "Доступ запрещён"}), 403

    rendered = render_template(
        'export_pdf.html',
        username=current_user.username,
        date=datetime.now(timezone.utc).isoformat(),
        coeffs=run.get_coeffs(),
        res_x1=run.result_x1,
        res_x2=run.result_x2,
        res_f=run.result_F,
        report=report_service.build(
            run,
            include_sensitivity=include_sensitivity,
            delta_equip=delta_equip,
            delta_income=delta_income,
            modernization_cost=modernization_cost,
        ),
        trace=report_service.trace_rows(run),
        plot_base64=payload.get('plot_base64'),
    )
    try:
        pdf = HTML(string=rendered).write_pdf()
    except Exception as error:
        return jsonify({
            "error": f"Не удалось сформировать PDF: {error}",
        }), 503

    return Response(pdf, mimetype='application/pdf', headers={
        'Content-Disposition': f'attachment;filename=run_{run_id}.pdf',
    })


@api_bp.route('/export/<int:run_id>.csv')
@login_required
def export_csv(run_id):
    """Выгружает сессию запуска в CSV-файл для последующей загрузки на сайт."""
    run = history_service.get_own(current_user, run_id)
    if run is None:
        return jsonify({"error": "Доступ запрещён"}), 403

    content = '\ufeff' + session_service.export_from_run(run)
    return Response(content, mimetype='text/csv', headers={
        'Content-Disposition': f'attachment;filename=session_{run_id}.csv',
    })


@api_bp.route('/session/import', methods=['POST'])
@login_required
def import_session():
    """Восстанавливает сессию из CSV-файла и повторяет сохранённый расчёт."""
    data = request.get_json(silent=True) or {}
    content = data.get('csv')
    if not isinstance(content, str) or not content.strip():
        raise ValueError("Передайте содержимое CSV-файла в поле «csv»")
    if len(content) > SessionService.MAX_FILE_SIZE:
        raise ValueError("Файл сессии слишком большой")

    method, task, params = session_service.load(content)
    method_data = {}
    if method == 'grid':
        method_data = {'grid_params': params}
    elif method == 'hooke':
        method_data = {'hooke_params': params}

    result, used_params = optimizer.run(method, task, method_data)
    run = history_service.record(current_user, method, task, result, used_params)
    history_service.commit()

    return jsonify({
        "id": run.id,
        "run_id": run.id,
        "method": method,
        "coeffs": task.to_dict(),
        "method_params": used_params,
        "result_x1": run.result_x1,
        "result_x2": run.result_x2,
        "result_F": run.result_F,
        "trace": result.trace,
    }), 200
