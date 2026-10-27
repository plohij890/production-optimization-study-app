from solver.utils import target_function, is_feasible, DEFAULT_CONSTRAINTS
import time


def penalty(point, constraints=None, penalty_coef=1e4):
    if constraints is None:
        constraints = DEFAULT_CONSTRAINTS
    violations = []
    for c in constraints:
        val = c["a1"] * point[0] + c["a2"] * point[1] - c["b"]
        violations.append(max(0.0, val))
    violations.append(max(0.0, -point[0]))
    violations.append(max(0.0, -point[1]))
    return penalty_coef * sum(v ** 2 for v in violations)


def evaluate(point, coeffs, penalty_coef):
    base = target_function(point[0], point[1], coeffs)
    cons = coeffs.get('constraints') if coeffs.get('constraints') is not None else DEFAULT_CONSTRAINTS
    pen = penalty(point, cons, penalty_coef)
    feas = is_feasible(point[0], point[1], cons)
    return base, base - pen, pen, feas


def solve_hooke(coeffs, x0, h0, alpha=0.5, eps=1e-3, penalty_coef=1e4):
    start = time.perf_counter()
    x_best = [max(0.0, x) for x in x0]
    h = [float(h0), float(h0)]
    iterations = 0
    evaluations = 0
    trace = []
    best_point = list(x0)
    best_value = -float('inf')

    def record(point, value, feas):
        nonlocal best_point, best_value
        if value > best_value:
            best_point = list(point)
            best_value = value

    f_act, f_pen, _, feas = evaluate(x_best, coeffs, penalty_coef)
    evaluations += 1
    record(x_best, f_pen, feas)

    # Список направлений: (множитель h1, множитель h2)
    DIRECTIONS = [
        (1, 0), (-1, 0), (0, 1), (0, -1),          # координатные
        (1, 1), (1, -1), (-1, 1), (-1, -1),        # 45°
        (2, 1), (2, -1), (-2, 1), (-2, -1),        # ~26°
        (4, 1), (4, -1), (-4, 1), (-4, -1),        # ~14°
        (1, 2), (1, -2), (-1, 2), (-1, -2),        # ~63°
        (1, 4), (1, -4), (-1, 4), (-1, -4),        # ~76°
    ]

    while h[0] > eps or h[1] > eps:
        iterations += 1
        base = list(x_best)
        base_pen = f_pen
        probes = []
        exploratory = list(base)
        exploratory_pen = base_pen
        exploratory_act = f_act

        for (dx, dy) in DIRECTIONS:
            trial = [exploratory[0] + dx * h[0], exploratory[1] + dy * h[1]]
            trial = [max(0.0, trial[0]), max(0.0, trial[1])]
            f_act_trial, f_pen_trial, _, feas_trial = evaluate(trial, coeffs, penalty_coef)
            evaluations += 1
            probes.append({'x1': trial[0], 'x2': trial[1], 'F_penalty': f_pen_trial, 'feasible': feas_trial})
            record(trial, f_pen_trial, feas_trial)
            
            if f_pen_trial > exploratory_pen:
                exploratory = list(trial)
                exploratory_pen = f_pen_trial
                exploratory_act = f_act_trial

        if exploratory_pen <= base_pen:
            h = [step * alpha for step in h]
            trace.append({
                'iteration': iterations,
                'type': 'shrink',
                'from_point': base,
                'to_point': base,
                'value_before': base_pen,
                'value_after': base_pen,
                'step_sizes': list(h),
                'probes': probes.copy()
            })
            continue

        x_best = list(exploratory)
        f_act = exploratory_act
        f_pen = exploratory_pen
        trace.append({
            'iteration': iterations,
            'type': 'exploratory',
            'from_point': base,
            'to_point': exploratory,
            'value_before': base_pen,
            'value_after': exploratory_pen,
            'step_sizes': list(h),
            'probes': probes.copy()
        })

        pattern = [exploratory[i] + (exploratory[i] - base[i]) for i in range(2)]
        pattern = [max(0.0, pattern[0]), max(0.0, pattern[1])]
        f_act_pattern, f_pen_pattern, _, feas_pattern = evaluate(pattern, coeffs, penalty_coef)
        evaluations += 1
        record(pattern, f_pen_pattern, feas_pattern)
        
        trace.append({
            'iteration': iterations,
            'type': 'pattern',
            'from_point': exploratory,
            'to_point': pattern,
            'value_before': exploratory_pen,
            'value_after': f_pen_pattern,
            'step_sizes': list(h),
            'probes': [{
                'x1': pattern[0], 'x2': pattern[1],
                'F_penalty': f_pen_pattern, 'feasible': feas_pattern
            }]
        })

        if f_pen_pattern > exploratory_pen:
            x_best = list(pattern)
            f_act = f_act_pattern
            f_pen = f_pen_pattern
        else:
            h = [step * alpha for step in h]
            trace.append({
                'iteration': iterations,
                'type': 'shrink',
                'from_point': exploratory,
                'to_point': exploratory,
                'value_before': exploratory_pen,
                'value_after': exploratory_pen,
                'step_sizes': list(h),
                'probes': []
            })

    if best_point is None:
        best_point = [800, 200]
        best_value = target_function(800, 200, coeffs)

    return {
        'best_point': best_point,
        'best_value': best_value,
        'evaluations': evaluations,
        'time_ms': (time.perf_counter() - start) * 1000,
        'iterations': iterations,
        'trace': trace
    }
