"""Метод Хука-Дживса для задачи максимизации с ограничениями."""

import time

from solver.utils import default_constraints, is_feasible, target_function

DIRECTIONS = [
    (1, 0), (-1, 0), (0, 1), (0, -1),
    (1, 1), (1, -1), (-1, 1), (-1, -1),
    (2, 1), (2, -1), (-2, 1), (-2, -1),
    (4, 1), (4, -1), (-4, 1), (-4, -1),
    (1, 2), (1, -2), (-1, 2), (-1, -2),
    (1, 4), (1, -4), (-1, 4), (-1, -4),
]


def penalty(point, constraints=None, penalty_coef=1e4):
    """Возвращает штраф за нарушение ограничений и неотрицательности."""
    if constraints is None:
        constraints = default_constraints()
    violations = []
    for constraint in constraints:
        value = constraint["a1"] * point[0] + constraint["a2"] * point[1] - constraint["b"]
        violations.append(max(0.0, value))
    violations.append(max(0.0, -point[0]))
    violations.append(max(0.0, -point[1]))
    return penalty_coef * sum(v ** 2 for v in violations)


def evaluate(point, coeffs, penalty_coef):
    """Возвращает целевое значение, штрафное значение, штраф и признак допустимости."""
    base = target_function(point[0], point[1], coeffs)
    constraints = coeffs.get('constraints')
    if constraints is None:
        constraints = default_constraints()
    pen = penalty(point, constraints, penalty_coef)
    feasible = is_feasible(point[0], point[1], constraints)
    return base, base - pen, pen, feasible


def solve_hooke(coeffs, x0, h0, alpha=0.5, eps=1e-3, penalty_coef=1e4):
    """Ищет максимум методом Хука-Дживса, начиная из точки x0.

    Выполняет исследовательский поиск по набору направлений, затем пробует
    шаг по образцу; если улучшения нет, дробит шаг в alpha раз до eps.
    """
    start = time.perf_counter()
    x_best = [max(0.0, x) for x in x0]
    step = [float(h0), float(h0)]
    iterations = 0
    evaluations = 0
    trace = []
    best_point = list(x0)
    best_value = -float('inf')

    def record(point, value):
        nonlocal best_point, best_value
        if value > best_value:
            best_point = list(point)
            best_value = value

    f_actual, f_penalty, _, _ = evaluate(x_best, coeffs, penalty_coef)
    evaluations += 1
    record(x_best, f_penalty)

    while step[0] > eps or step[1] > eps:
        iterations += 1
        base = list(x_best)
        base_penalty = f_penalty
        exploratory = list(base)
        exploratory_penalty = base_penalty
        exploratory_actual = f_actual
        probes = []

        for dx, dy in DIRECTIONS:
            trial = [exploratory[0] + dx * step[0], exploratory[1] + dy * step[1]]
            trial = [max(0.0, trial[0]), max(0.0, trial[1])]
            trial_actual, trial_penalty, _, trial_feasible = evaluate(trial, coeffs, penalty_coef)
            evaluations += 1
            probes.append({
                'x1': trial[0],
                'x2': trial[1],
                'F_penalty': trial_penalty,
                'feasible': trial_feasible,
            })
            record(trial, trial_penalty)

            if trial_penalty > exploratory_penalty:
                exploratory = list(trial)
                exploratory_penalty = trial_penalty
                exploratory_actual = trial_actual

        if exploratory_penalty <= base_penalty:
            step = [value * alpha for value in step]
            trace.append({
                'iteration': iterations,
                'type': 'shrink',
                'from_point': base,
                'to_point': base,
                'value_before': base_penalty,
                'value_after': base_penalty,
                'step_sizes': list(step),
                'probes': probes.copy(),
            })
            continue

        x_best = list(exploratory)
        f_actual = exploratory_actual
        f_penalty = exploratory_penalty
        trace.append({
            'iteration': iterations,
            'type': 'exploratory',
            'from_point': base,
            'to_point': exploratory,
            'value_before': base_penalty,
            'value_after': exploratory_penalty,
            'step_sizes': list(step),
            'probes': probes.copy(),
        })

        pattern = [exploratory[i] + (exploratory[i] - base[i]) for i in range(2)]
        pattern = [max(0.0, pattern[0]), max(0.0, pattern[1])]
        pattern_actual, pattern_penalty, _, pattern_feasible = evaluate(pattern, coeffs, penalty_coef)
        evaluations += 1
        record(pattern, pattern_penalty)

        trace.append({
            'iteration': iterations,
            'type': 'pattern',
            'from_point': exploratory,
            'to_point': pattern,
            'value_before': exploratory_penalty,
            'value_after': pattern_penalty,
            'step_sizes': list(step),
            'probes': [{
                'x1': pattern[0],
                'x2': pattern[1],
                'F_penalty': pattern_penalty,
                'feasible': pattern_feasible,
            }],
        })

        if pattern_penalty > exploratory_penalty:
            x_best = list(pattern)
            f_actual = pattern_actual
            f_penalty = pattern_penalty
        else:
            step = [value * alpha for value in step]
            trace.append({
                'iteration': iterations,
                'type': 'shrink',
                'from_point': exploratory,
                'to_point': exploratory,
                'value_before': exploratory_penalty,
                'value_after': exploratory_penalty,
                'step_sizes': list(step),
                'probes': [],
            })

    return {
        'best_point': best_point,
        'best_value': best_value,
        'evaluations': evaluations,
        'time_ms': (time.perf_counter() - start) * 1000,
        'iterations': iterations,
        'trace': trace,
    }
