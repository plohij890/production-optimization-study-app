from flask import Blueprint, request, jsonify, Response, render_template
from flask_login import login_required, current_user
from solver.utils import validate_grid_params, validate_hooke_params, parse_coeffs
from solver.grid import solve_grid
from solver.hooke_jeeves import solve_hooke
from solver.simplex import solve_simplex
from solver.model_builder import build_coeffs_from_human, build_latex, build_model_text
from solver.sensitivity import apply_equipment_delta, apply_income_delta, compute_shadow_price, payback_days
from models import Run, SensitivityResult
from extensions import db
import json
import csv
import io
from datetime import datetime

try:
    from weasyprint import HTML
except Exception:
    HTML = None

api_bp = Blueprint('api', __name__, url_prefix='/api')

@api_bp.errorhandler(ValueError)
def handle_value_error(e):
    return jsonify({"error": str(e)}), 400

@api_bp.errorhandler(404)
def handle_404(e):
    return jsonify({"error": "Не найдено"}), 404

@api_bp.errorhandler(403)
def handle_403(e):
    return jsonify({"error": "Доступ запрещён"}), 403


def resolve_coeffs(data):
    """Возвращает coeffs из тела запроса.

    Поддерживает два формата:
    - {"human": {...}} — «человеческий» ввод, строится математическая модель;
    - {"coeffs": {...}} — готовые коэффициенты (как было раньше).
    """
    if data.get('human') is not None:
        return build_coeffs_from_human(data['human'])
    return parse_coeffs(data.get('coeffs', {}))


# --- SENSITIVITY ROUTES ---

@api_bp.route('/sensitivity', methods=['POST'])
@login_required
def sensitivity_api():
    data = request.get_json()
    base_run_id = data.get('base_run_id')
    method = data.get('method', 'grid')
    delta_equip = data.get('delta_equip', 0.0)
    delta_income = data.get('delta_income', 0.0)

    if base_run_id:
        base_run = Run.query.get_or_404(base_run_id)
        if base_run.user_id != current_user.id: return jsonify({"error": "Доступ запрещён"}), 403
        coeffs = base_run.get_coeffs()
    else:
        coeffs = {"c1": 1.0, "c2": 3.0, "constraints": [{"a1": 0.02, "a2": 0.04, "b": 24}, {"a1": 1.0, "a2": 4.0, "b": 1600}]}

    # Base run calculation if not provided
    if base_run_id:
        base_res = {"best_point": [base_run.result_x1, base_run.result_x2], "best_value": base_run.result_F}
    else:
        # Use defaults for coefficients if not provided
        base_coeffs = {"c1": 1.0, "c2": 3.0, "constraints": [{"a1": 0.02, "a2": 0.04, "b": 24}, {"a1": 0.1, "a2": 0.4, "b": 160}]}
        if method == 'grid':
            h, ranges, compact = validate_grid_params({'h': 10}, base_coeffs["constraints"])
            base_res = solve_grid(base_coeffs, h, ranges, compact)
        elif method == 'hooke':
            base_res = solve_hooke(base_coeffs, [0, 0], 100, 0.5, 0.001)
        else:
            # Симплекс-метод: точное решение без дополнительных параметров.
            base_res = solve_simplex(base_coeffs)

    # Modifications
    new_coeffs = apply_equipment_delta(coeffs, delta_equip)
    new_coeffs = apply_income_delta(new_coeffs, delta_income)

    # New calculation
    if method == 'grid':
        params = data.get('grid_params', {'h': 10})
        h, ranges, compact = validate_grid_params(params, new_coeffs["constraints"])
        new_res = solve_grid(new_coeffs, h, ranges, compact)
    elif method == 'hooke':
        params = data.get('hooke_params', {'x0': [0, 0]})
        x0, h0, alpha, eps = validate_hooke_params(params)
        new_res = solve_hooke(new_coeffs, x0, h0, alpha, eps)
    else:
        # Симплекс-метод: параметры не требуются.
        new_res = solve_simplex(new_coeffs)

    # Save
    sen_res = SensitivityResult(user_id=current_user.id, base_run_id=base_run_id, delta_equip=delta_equip,
                                delta_income=delta_income, new_method=method, new_result_x1=new_res['best_point'][0],
                                new_result_x2=new_res['best_point'][1], new_result_F=new_res['best_value'])
    db.session.add(sen_res); db.session.commit()

    shadow = compute_shadow_price(base_res['best_value'], new_res['best_value'], delta_equip)
    add_inc = (new_res['best_value'] - base_res['best_value']) 
    
    return jsonify({
        "base": {"x1": base_res['best_point'][0], "x2": base_res['best_point'][1], "F": base_res['best_value'], "coeffs": coeffs},
        "modified": {"x1": new_res['best_point'][0], "x2": new_res['best_point'][1], "F": new_res['best_value'], "coeffs": new_coeffs},
        "deltas": {
            "delta_x1": new_res['best_point'][0] - base_res['best_point'][0],
            "delta_x2": new_res['best_point'][1] - base_res['best_point'][1],
            "delta_F_abs": new_res['best_value'] - base_res['best_value'],
            "delta_F_percent": ((new_res['best_value'] - base_res['best_value']) / base_res['best_value'] * 100) if base_res['best_value'] else 0
        },
        "shadow_price_equipment": shadow,
        "additional_income_per_day": add_inc,
        "payback_days_100": payback_days(add_inc, 6666.67)
    })

@api_bp.route('/sensitivity/history', methods=['GET'])
@login_required
def sensitivity_history():
    results = SensitivityResult.query.filter_by(user_id=current_user.id).order_by(SensitivityResult.created_at.desc()).limit(10).all()
    return jsonify({"results": [{"id": r.id, "delta_equip": r.delta_equip, "delta_income": r.delta_income, "new_method": r.new_method, "new_result_F": r.new_result_F, "created_at": r.created_at.isoformat()} for r in results]})

@api_bp.route('/solve/grid', methods=['POST'])
@login_required
def solve_grid_api():
    data = request.get_json()
    coeffs = resolve_coeffs(data)
    h, ranges, compact = validate_grid_params(data, coeffs["constraints"])
    result = solve_grid(coeffs, h, ranges, compact)
    
    run = Run(user_id=current_user.id, method='grid', result_x1=result['best_point'][0], 
              result_x2=result['best_point'][1], result_F=result['best_value'],
              evaluations=result['evaluations'], time_ms=result['time_ms'],
              feasible_count=result['feasible_count'], total_count=result['total_count'])
    run.set_coeffs(coeffs); run.set_params({'h': h, 'ranges': ranges, 'compact': compact})
    run.set_trace(result['trace'])
    db.session.add(run); db.session.commit()
    return jsonify({"run_id": run.id, "result": result}), 200

@api_bp.route('/solve/hooke', methods=['POST'])
@login_required
def solve_hooke_api():
    data = request.get_json()
    coeffs = resolve_coeffs(data)
    x0, h0, alpha, eps = validate_hooke_params(data)
    result = solve_hooke(coeffs, x0, h0, alpha, eps)
    
    run = Run(user_id=current_user.id, method='hooke', result_x1=result['best_point'][0], 
              result_x2=result['best_point'][1], result_F=result['best_value'],
              evaluations=result['evaluations'], time_ms=result['time_ms'], iterations=result['iterations'])
    run.set_coeffs(coeffs); run.set_params({'x0': x0, 'h0': h0, 'alpha': alpha, 'eps': eps})
    run.set_trace(result['trace'])
    db.session.add(run); db.session.commit()
    return jsonify({"run_id": run.id, "result": result}), 200

@api_bp.route('/solve/simplex', methods=['POST'])
@login_required
def solve_simplex_api():
    """Решение задачи линейного программирования симплекс-методом."""
    data = request.get_json()
    coeffs = resolve_coeffs(data)
    result = solve_simplex(coeffs)

    run = Run(user_id=current_user.id, method='simplex',
              result_x1=result['best_point'][0], result_x2=result['best_point'][1],
              result_F=result['best_value'], evaluations=result['evaluations'],
              time_ms=result['time_ms'], iterations=result['iterations'])
    run.set_coeffs(coeffs)
    run.set_params({})
    run.set_trace(result['trace'])
    db.session.add(run); db.session.commit()
    return jsonify({"run_id": run.id, "result": result}), 200

# --- MODEL BUILDER ROUTE ---

@api_bp.route('/model/build', methods=['POST'])
@login_required
def build_model_api():
    """Строит математическую модель из «человеческого» ввода."""
    data = request.get_json() or {}
    coeffs = build_coeffs_from_human(data)
    return jsonify({
        "coeffs": coeffs,
        "latex": build_latex(coeffs),
        "model_text": build_model_text(coeffs)
    }), 200

# --- COMPARE ROUTE ---

@api_bp.route('/compare', methods=['POST'])
@login_required
def compare_api():
    data = request.get_json()
    coeffs = parse_coeffs(data.get('coeffs', {}))
    # Какие методы сравнивать (по умолчанию — все три).
    requested = data.get('methods')
    if not isinstance(requested, list) or not requested:
        requested = ['grid', 'hooke', 'simplex']
    methods = [m for m in requested if m in ('grid', 'hooke', 'simplex')]
    if not methods:
        methods = ['grid', 'hooke', 'simplex']
    
    runs = {}            # method -> Run
    res_by_method = {}   # method -> результат солвера

    if 'grid' in methods:
        h, ranges, compact = validate_grid_params(data.get('grid_params', {}), coeffs["constraints"])
        res_grid = solve_grid(coeffs, h, ranges, compact)
        run = Run(user_id=current_user.id, method='grid', result_x1=res_grid['best_point'][0],
                  result_x2=res_grid['best_point'][1], result_F=res_grid['best_value'],
                  evaluations=res_grid['evaluations'], time_ms=res_grid['time_ms'],
                  feasible_count=res_grid['feasible_count'], total_count=res_grid['total_count'])
        run.set_coeffs(coeffs)
        run.set_params({'h': h, 'ranges': ranges, 'compact': compact})
        run.set_trace(res_grid['trace'])
        runs['grid'] = run
        res_by_method['grid'] = res_grid
        db.session.add(run)

    if 'hooke' in methods:
        x0, h0, alpha, eps = validate_hooke_params(data.get('hooke_params', {}))
        res_hooke = solve_hooke(coeffs, x0, h0, alpha, eps)
        run = Run(user_id=current_user.id, method='hooke',
                  result_x1=res_hooke['best_point'][0], result_x2=res_hooke['best_point'][1],
                  result_F=res_hooke['best_value'], evaluations=res_hooke['evaluations'],
                  time_ms=res_hooke['time_ms'], iterations=res_hooke['iterations'])
        run.set_coeffs(coeffs)
        run.set_params({'x0': x0, 'h0': h0, 'alpha': alpha, 'eps': eps})
        run.set_trace(res_hooke['trace'])
        runs['hooke'] = run
        res_by_method['hooke'] = res_hooke
        db.session.add(run)

    if 'simplex' in methods:
        # Симплекс-метод: дополнительные параметры не нужны.
        res_simplex = solve_simplex(coeffs)
        run = Run(user_id=current_user.id, method='simplex',
                  result_x1=res_simplex['best_point'][0], result_x2=res_simplex['best_point'][1],
                  result_F=res_simplex['best_value'], evaluations=res_simplex['evaluations'],
                  time_ms=res_simplex['time_ms'], iterations=res_simplex['iterations'])
        run.set_coeffs(coeffs)
        run.set_params({})
        run.set_trace(res_simplex['trace'])
        runs['simplex'] = run
        res_by_method['simplex'] = res_simplex
        db.session.add(run)

    db.session.commit()

    def build_summary(run_obj, res):
        return {
            'run_id': run_obj.id,
            'x1': res['best_point'][0],
            'x2': res['best_point'][1],
            'F': res['best_value'],
            'evaluations': res['evaluations'],
            'time_ms': res['time_ms'],
            'iterations': res.get('iterations')
        }

    summaries = {m: build_summary(runs[m], res_by_method[m]) for m in methods}

    def deviations(a, b):
        F_abs = abs(a['F'] - b['F'])
        denom = max(abs(a['F']), abs(b['F']), 1e-9)
        return {
            'deviation_F_abs': F_abs,
            'deviation_F_rel': (F_abs / denom) * 100,
            'deviation_x1': abs(a['x1'] - b['x1']),
            'deviation_x2': abs(a['x2'] - b['x2'])
        }

    reference = {'x1': 800, 'x2': 200, 'F': 1400}
    comparison = {'reference': reference}
    # Парные отклонения между доступными методами.
    for a, b in (('grid', 'hooke'), ('hooke', 'grid'), ('simplex', 'grid')):
        if a in summaries and b in summaries:
            comparison[a] = deviations(summaries[a], summaries[b])
    for m in methods:
        comparison[f'{m}_vs_reference'] = deviations(summaries[m], reference)

    payload = {'comparison': comparison}
    payload.update(summaries)
    return jsonify(payload)

# --- HISTORY ROUTES ---

@api_bp.route('/history', methods=['GET'])
@login_required
def get_history():
    offset = int(request.args.get('offset', 0))
    limit = int(request.args.get('limit', 5))
    limit = min(limit, 100)

    query = Run.query.filter_by(user_id=current_user.id)\
                     .order_by(Run.created_at.desc())
    total = query.count()
    runs = query.offset(offset).limit(limit).all()
    has_more = offset + len(runs) < total

    return jsonify({
        "runs": [{
            "id": r.id,
            "method": r.method,
            "result_x1": r.result_x1,
            "result_x2": r.result_x2,
            "result_F": r.result_F,
            "evaluations": r.evaluations,
            "time_ms": r.time_ms,
            "iterations": r.iterations,
            "created_at": r.created_at.isoformat()
        } for r in runs],
        "has_more": has_more,
        "total": total,
        "offset": offset,
        "limit": limit
    })

@api_bp.route('/history/<int:run_id>', methods=['GET'])
@login_required
def get_run(run_id):
    run = Run.query.get_or_404(run_id)
    if run.user_id != current_user.id: return jsonify({"error": "Доступ запрещён"}), 403
    return jsonify({
        "id": run.id, "method": run.method,
        "result_x1": run.result_x1, "result_x2": run.result_x2,
        "result_F": run.result_F,
        "coeffs": run.get_coeffs(),
        "method_params": run.get_params(),
        "trace": run.get_trace(),
        "created_at": run.created_at.isoformat()
    })

@api_bp.route('/history/<int:run_id>/load', methods=['POST'])
@login_required
def load_run(run_id):
    run = Run.query.get_or_404(run_id)
    if run.user_id != current_user.id: return jsonify({"error": "Доступ запрещён"}), 403
    return jsonify({
        "id": run.id,
        "method": run.method,
        "coeffs": run.get_coeffs(),
        "method_params": run.get_params(),
        "result_x1": run.result_x1,
        "result_x2": run.result_x2,
        "result_F": run.result_F,
        "trace": run.get_trace()
    })

@api_bp.route('/history/<int:run_id>', methods=['DELETE'])
@login_required
def delete_run(run_id):
    run = Run.query.get_or_404(run_id)
    if run.user_id != current_user.id: return jsonify({"error": "Доступ запрещён"}), 403
    db.session.delete(run); db.session.commit()
    return '', 204

@api_bp.route('/export/pdf', methods=['POST'])
@login_required
def export_pdf():
    if HTML is None:
        return jsonify({"error": "PDF недоступен: WeasyPrint не установлен"}), 503
    payload = request.get_json() or {}
    run_id = payload.get('run_id')
    plot_base64 = payload.get('plot_base64')
    if not run_id:
        return jsonify({"error": "run_id обязателен"}), 400
    run = Run.query.get_or_404(run_id)
    if run.user_id != current_user.id:
        return jsonify({"error": "Доступ запрещён"}), 403
    trace = run.get_trace()
    rendered = render_template('export_pdf.html',
                               username=current_user.username,
                               date=datetime.utcnow().isoformat(),
                               coeffs=run.get_coeffs(),
                               res_x1=run.result_x1,
                               res_x2=run.result_x2,
                               res_f=run.result_F,
                               trace=trace[:50] if isinstance(trace, list) else trace.get('best_history', []),
                               plot_base64=plot_base64)
    pdf = HTML(string=rendered).write_pdf()
    return Response(pdf, mimetype='application/pdf', headers={
        'Content-Disposition': f'attachment;filename=run_{run_id}.pdf'
    })


@api_bp.route('/export/<int:run_id>.csv')
@login_required
def export_csv(run_id):
    run = Run.query.get_or_404(run_id)
    if run.user_id != current_user.id: return jsonify({"error": "Доступ запрещён"}), 403
    si = io.StringIO(); si.write('\ufeff'); cw = csv.writer(si)
    trace = run.get_trace()
    if run.method == 'grid':
        for row in trace.get('best_history', []):
            cw.writerow([row['i'], row['x1'], row['x2'], row['F']])
    elif run.method == 'simplex':
        # Строки — симплекс-таблицы по итерациям, столбцы — базис и переменные.
        iterations = trace.get('iterations', [])
        variables = iterations[0]['variables'] if iterations else ['x1', 'x2', 's1', 's2']
        cw.writerow(['iteration', 'basis'] + variables + ['RHS'])
        for it in iterations:
            bas = it.get('basis', [])
            for i, row in enumerate(it.get('tableau', [])):
                label = bas[i] if i < len(bas) else 'Z'
                cw.writerow([it.get('iteration'), label] + list(row))
        # Финальная таблица отмечается отдельной секцией.
        final_basis = trace.get('final_basis', [])
        for i, row in enumerate(trace.get('final_tableau', [])):
            label = final_basis[i] if i < len(final_basis) else 'Z'
            cw.writerow(['final', label] + list(row))
    else:
        for row in trace:
            cw.writerow([row.get('iteration'), row.get('type'), row.get('value_before'), row.get('value_after')])
    return Response(si.getvalue(), mimetype='text/csv', headers={"Content-Disposition": f"attachment;filename=run_{run_id}.csv"})

@api_bp.route('/export/<int:run_id>.json')
@login_required
def export_json(run_id):
    run = Run.query.get_or_404(run_id)
    if run.user_id != current_user.id: return jsonify({"error": "Доступ запрещён"}), 403
    data = {
        "id": run.id,
        "method": run.method,
        "result_x1": run.result_x1,
        "result_x2": run.result_x2,
        "coeffs": run.get_coeffs(),
        "method_params": run.get_params(),
        "trace": run.get_trace()
    }
    return jsonify(data)
