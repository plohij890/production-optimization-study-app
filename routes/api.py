"""REST API: решение задач, сравнение методов, история и экспорт результатов."""

from datetime import datetime, timezone

from flask import Blueprint, Response, jsonify, render_template, request
from flask_login import current_user, login_required

from extensions import db
from models import Run, SensitivityResult
from solver.grid import solve_grid
from solver.hooke_jeeves import solve_hooke
from solver.model_builder import build_coeffs_from_human, build_latex, build_model_text
from solver.report import build_report
from solver.sensitivity import (
    apply_equipment_delta,
    apply_income_delta,
    compute_shadow_price,
    payback_days,
)
from solver.session_io import parse_session_csv, session_to_csv
from solver.simplex import solve_simplex
from solver.utils import (
    objective_sign,
    parse_coeffs,
    validate_grid_params,
    validate_hooke_params,
)

try:
    from weasyprint import HTML
except Exception:
    HTML = None

api_bp = Blueprint('api', __name__, url_prefix='/api')

METHODS = ('grid', 'hooke', 'simplex')

EVALUATIONS_KIND = {
    'grid': 'узлы сетки',
    'hooke': 'пробы',
    'simplex': 'пивоты',
}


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


def resolve_coeffs(data):
    """Строит коэффициенты задачи из «человеческого» либо экспертного ввода."""
    if data.get('human') is not None:
        return build_coeffs_from_human(data['human'])
    return parse_coeffs(data.get('coeffs', {}))


def request_number(data, key, default=0.0):
    """Берёт числовое поле из JSON, подставляя значение по умолчанию."""
    value = data.get(key, default)
    if value is None or value == '':
        return default
    try:
        return float(value)
    except (TypeError, ValueError):
        raise ValueError(f"Поле «{key}» должно быть числом") from None


def run_method(method, coeffs, data=None):
    """Запускает метод оптимизации и возвращает результат вместе с его параметрами."""
    data = data or {}
    if method == 'grid':
        grid_params = data.get('grid_params')
        if grid_params is None:
            grid_params = {'h': data.get('h', 10)}
        h, ranges, compact = validate_grid_params(grid_params, coeffs['constraints'])
        result = solve_grid(coeffs, h, ranges, compact)
        return result, {'h': h, 'ranges': ranges, 'compact': compact}
    if method == 'hooke':
        hooke_params = data.get('hooke_params')
        if hooke_params is None:
            hooke_params = {key: data[key] for key in ('x0', 'h0', 'alpha', 'eps')
                            if key in data}
        x0, h0, alpha, eps = validate_hooke_params(hooke_params)
        result = solve_hooke(coeffs, x0, h0, alpha, eps)
        return result, {'x0': x0, 'h0': h0, 'alpha': alpha, 'eps': eps}
    if method == 'simplex':
        return solve_simplex(coeffs), {}
    raise ValueError(f"Неизвестный метод оптимизации: {method}")


def save_run(method, coeffs, result, params):
    """Добавляет запуск в историю текущего пользователя без фиксации транзакции."""
    run = Run(
        user_id=current_user.id,
        method=method,
        result_x1=result['best_point'][0],
        result_x2=result['best_point'][1],
        result_F=result['best_value'],
        evaluations=result['evaluations'],
        time_ms=result['time_ms'],
        iterations=result.get('iterations'),
        feasible_count=result.get('feasible_count'),
        total_count=result.get('total_count'),
    )
    run.set_coeffs(coeffs)
    run.set_params(params)
    run.set_trace(result['trace'])
    db.session.add(run)
    return run


def get_own_run(run_id):
    """Возвращает запуск текущего пользователя либо None при отсутствии прав."""
    run = db.get_or_404(Run, run_id)
    if run.user_id != current_user.id:
        return None
    return run


@api_bp.route('/sensitivity', methods=['POST'])
@login_required
def sensitivity_api():
    """Пересчитывает задачу при изменении расхода ресурса или дохода.

    Требует либо сохранённый запуск (base_run_id), либо коэффициенты (coeffs).
    """
    data = request.get_json() or {}
    base_run_id = data.get('base_run_id')
    method = data.get('method', 'grid')
    delta_equip = request_number(data, 'delta_equip')
    delta_income = request_number(data, 'delta_income')

    if base_run_id:
        try:
            base_run_id = int(base_run_id)
        except (TypeError, ValueError):
            raise ValueError("base_run_id должен быть целым числом") from None
        base_run = get_own_run(base_run_id)
        if base_run is None:
            return jsonify({"error": "Доступ запрещён"}), 403
        coeffs = base_run.get_coeffs()
        base_result = {
            'best_point': [base_run.result_x1, base_run.result_x2],
            'best_value': base_run.result_F,
        }
    else:
        if data.get('coeffs') is None:
            raise ValueError(
                "Передайте коэффициенты задачи (coeffs) или сохранённый запуск (base_run_id)")
        coeffs = parse_coeffs(data['coeffs'])
        base_result, _ = run_method(method, coeffs, data)

    new_coeffs = apply_income_delta(apply_equipment_delta(coeffs, delta_equip), delta_income)
    new_result, _ = run_method(method, new_coeffs, data)

    db.session.add(SensitivityResult(
        user_id=current_user.id,
        base_run_id=base_run_id,
        delta_equip=delta_equip,
        delta_income=delta_income,
        new_method=method,
        new_result_x1=new_result['best_point'][0],
        new_result_x2=new_result['best_point'][1],
        new_result_F=new_result['best_value'],
    ))
    db.session.commit()

    base_value = base_result['best_value']
    sense = objective_sign(coeffs.get('objective'))
    raw_change = new_result['best_value'] - base_value
    additional_income = sense * raw_change
    base_capacity = coeffs['constraints'][0]['b']

    return jsonify({
        "base": {
            "x1": base_result['best_point'][0],
            "x2": base_result['best_point'][1],
            "F": base_value,
            "coeffs": coeffs,
        },
        "modified": {
            "x1": new_result['best_point'][0],
            "x2": new_result['best_point'][1],
            "F": new_result['best_value'],
            "coeffs": new_coeffs,
        },
        "deltas": {
            "delta_x1": new_result['best_point'][0] - base_result['best_point'][0],
            "delta_x2": new_result['best_point'][1] - base_result['best_point'][1],
            "delta_F_abs": raw_change,
            "delta_F_percent": (raw_change / abs(base_value) * 100) if base_value else 0,
        },
        "objective": 'min' if sense < 0 else 'max',
        "shadow_price_capacity": sense * compute_shadow_price(
            base_value, new_result['best_value'], delta_equip, base_capacity),
        "additional_income_per_day": additional_income,
        "payback_days": payback_days(additional_income, data.get('modernization_cost')),
    })


@api_bp.route('/sensitivity/history', methods=['GET'])
@login_required
def sensitivity_history():
    """Возвращает последние результаты анализа чувствительности пользователя."""
    results = (SensitivityResult.query
               .filter_by(user_id=current_user.id)
               .order_by(SensitivityResult.created_at.desc())
               .limit(10)
               .all())
    return jsonify({"results": [{
        "id": result.id,
        "delta_equip": result.delta_equip,
        "delta_income": result.delta_income,
        "new_method": result.new_method,
        "new_result_F": result.new_result_F,
        "created_at": result.created_at.isoformat(),
    } for result in results]})


@api_bp.route('/solve/grid', methods=['POST'])
@login_required
def solve_grid_api():
    """Решает задачу методом сетки и сохраняет запуск."""
    data = request.get_json() or {}
    coeffs = resolve_coeffs(data)
    h, ranges, compact = validate_grid_params(data, coeffs['constraints'])
    result = solve_grid(coeffs, h, ranges, compact)
    run = save_run('grid', coeffs, result, {'h': h, 'ranges': ranges, 'compact': compact})
    db.session.commit()
    return jsonify({"run_id": run.id, "result": result}), 200


@api_bp.route('/solve/hooke', methods=['POST'])
@login_required
def solve_hooke_api():
    """Решает задачу методом Хука-Дживса и сохраняет запуск."""
    data = request.get_json() or {}
    coeffs = resolve_coeffs(data)
    x0, h0, alpha, eps = validate_hooke_params(data)
    result = solve_hooke(coeffs, x0, h0, alpha, eps)
    run = save_run('hooke', coeffs, result, {'x0': x0, 'h0': h0, 'alpha': alpha, 'eps': eps})
    db.session.commit()
    return jsonify({"run_id": run.id, "result": result}), 200


@api_bp.route('/solve/simplex', methods=['POST'])
@login_required
def solve_simplex_api():
    """Решает задачу симплекс-методом и сохраняет запуск."""
    data = request.get_json() or {}
    coeffs = resolve_coeffs(data)
    result = solve_simplex(coeffs)
    run = save_run('simplex', coeffs, result, {})
    db.session.commit()
    return jsonify({"run_id": run.id, "result": result}), 200


@api_bp.route('/model/build', methods=['POST'])
@login_required
def build_model_api():
    """Строит математическую модель из «человеческого» ввода."""
    data = request.get_json() or {}
    coeffs = build_coeffs_from_human(data)
    return jsonify({
        "coeffs": coeffs,
        "latex": build_latex(coeffs),
        "model_text": build_model_text(coeffs),
    }), 200


@api_bp.route('/compare', methods=['POST'])
@login_required
def compare_api():
    """Считает выбранные методы и сравнивает их с точным решением симплекса."""
    data = request.get_json() or {}
    coeffs = parse_coeffs(data.get('coeffs', {}))

    requested = data.get('methods')
    if not isinstance(requested, list) or not requested:
        requested = list(METHODS)
    methods = [method for method in requested if method in METHODS]
    if not methods:
        methods = list(METHODS)

    runs = {}
    results = {}
    for method in methods:
        result, params = run_method(method, coeffs, data)
        results[method] = result
        runs[method] = save_run(method, coeffs, result, params)
    db.session.commit()

    reference_result = solve_simplex(coeffs)
    reference = {
        'method': 'simplex',
        'x1': reference_result['best_point'][0],
        'x2': reference_result['best_point'][1],
        'F': reference_result['best_value'],
    }

    summaries = {}
    for method in methods:
        result = results[method]
        summaries[method] = {
            'run_id': runs[method].id,
            'x1': result['best_point'][0],
            'x2': result['best_point'][1],
            'F': result['best_value'],
            'evaluations': result['evaluations'],
            'evaluations_kind': EVALUATIONS_KIND[method],
            'time_ms': result['time_ms'],
            'iterations': result.get('iterations'),
        }

    def deviations(summary, reference_point):
        """Считает абсолютные и относительные отклонения от точного решения."""
        difference = abs(summary['F'] - reference_point['F'])
        denominator = max(abs(reference_point['F']), 1e-9)
        return {
            'deviation_F_abs': difference,
            'deviation_F_rel': (difference / denominator) * 100,
            'deviation_x1': abs(summary['x1'] - reference_point['x1']),
            'deviation_x2': abs(summary['x2'] - reference_point['x2']),
        }

    comparison = {'reference': reference, 'coeffs': coeffs}
    for method in methods:
        comparison[method] = deviations(summaries[method], reference)
        comparison[f'{method}_vs_reference'] = comparison[method]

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

    query = (Run.query
             .filter_by(user_id=current_user.id)
             .order_by(Run.created_at.desc()))
    total = query.count()
    runs = query.offset(offset).limit(limit).all()

    return jsonify({
        "runs": [{
            "id": run.id,
            "method": run.method,
            "result_x1": run.result_x1,
            "result_x2": run.result_x2,
            "result_F": run.result_F,
            "evaluations": run.evaluations,
            "time_ms": run.time_ms,
            "iterations": run.iterations,
            "created_at": run.created_at.isoformat(),
        } for run in runs],
        "has_more": offset + len(runs) < total,
        "total": total,
        "offset": offset,
        "limit": limit,
    })


@api_bp.route('/history/<int:run_id>', methods=['GET'])
@login_required
def get_run(run_id):
    """Возвращает полные данные запуска пользователя."""
    run = get_own_run(run_id)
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
    run = get_own_run(run_id)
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
    run = get_own_run(run_id)
    if run is None:
        return jsonify({"error": "Доступ запрещён"}), 403
    db.session.delete(run)
    db.session.commit()
    return '', 204


def trace_rows(run, limit=50):
    """Готовит строки трассировки для PDF-отчёта."""
    trace = run.get_trace()
    if run.method == 'hooke':
        return trace[:limit] if isinstance(trace, list) else []
    if run.method == 'grid':
        return trace.get('best_history', [])[:limit]
    rows = []
    for iteration in (trace.get('iterations') or [])[:limit]:
        rows.append({
            'type': 'симплекс',
            'from_point': iteration.get('basis'),
            'to_point': iteration.get('entering'),
            'value_before': iteration.get('objective'),
            'value_after': iteration.get('leaving'),
            'step_sizes': None,
        })
    return rows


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

    run = get_own_run(run_id)
    if run is None:
        return jsonify({"error": "Доступ запрещён"}), 403

    coeffs = run.get_coeffs()
    report = build_report(
        run.method,
        coeffs,
        [run.result_x1 or 0.0, run.result_x2 or 0.0],
        run.result_F if run.result_F is not None else 0.0,
        run.get_params(),
    )

    rendered = render_template(
        'export_pdf.html',
        username=current_user.username,
        date=datetime.now(timezone.utc).isoformat(),
        coeffs=coeffs,
        res_x1=run.result_x1,
        res_x2=run.result_x2,
        res_f=run.result_F,
        report=report,
        trace=trace_rows(run),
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


MAX_SESSION_FILE_SIZE = 1_000_000


@api_bp.route('/export/<int:run_id>.csv')
@login_required
def export_csv(run_id):
    """Выгружает сессию запуска в CSV-файл для последующей загрузки на сайт."""
    run = get_own_run(run_id)
    if run is None:
        return jsonify({"error": "Доступ запрещён"}), 403

    content = '\ufeff' + session_to_csv(run.method, run.get_coeffs(), run.get_params())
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
    if len(content) > MAX_SESSION_FILE_SIZE:
        raise ValueError("Файл сессии слишком большой")

    method, coeffs, params = parse_session_csv(content)
    method_data = {}
    if method == 'grid':
        method_data = {'grid_params': params}
    elif method == 'hooke':
        method_data = {'hooke_params': params}

    result, used_params = run_method(method, coeffs, method_data)
    run = save_run(method, coeffs, result, used_params)
    db.session.commit()

    return jsonify({
        "id": run.id,
        "run_id": run.id,
        "method": method,
        "coeffs": coeffs,
        "method_params": used_params,
        "result_x1": run.result_x1,
        "result_x2": run.result_x2,
        "result_F": run.result_F,
        "trace": result['trace'],
    }), 200
