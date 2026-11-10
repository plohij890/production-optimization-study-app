"""Метод Хука-Дживса для поиска максимума или минимума с ограничениями."""

import time

from solver.utils import (
    default_constraints,
    is_feasible,
    objective_sign,
    target_function,
)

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
    """Возвращает F, штрафную оценку, штраф и признак допустимости.

    Штрафная оценка всегда максимизируется: для задачи минимизации она равна
    -F - штраф, поэтому все сравнения в поиске остаются однотипными.
    """
    base = target_function(point[0], point[1], coeffs)
    constraints = coeffs.get('constraints')
    if constraints is None:
        constraints = default_constraints()
    pen = penalty(point, constraints, penalty_coef)
    feasible = is_feasible(point[0], point[1], constraints)
    score = objective_sign(coeffs.get('objective')) * base - pen
    return base, score, pen, feasible


def solve_hooke(coeffs, x0, h0, alpha=0.5, eps=1e-3, penalty_coef=1e4):
    """Ищет максимум или минимум методом Хука-Дживса, начиная из точки x0.

    Выполняет исследовательский поиск по набору направлений, затем пробует
    шаг по образцу; если улучшения нет, дробит шаг в alpha раз до eps.
    """
    start = time.perf_counter()
    x_best = [max(0.0, x) for x in x0]
    step = [float(h0), float(h0)]
    iterations = 0
    evaluations = 0
    trace = []
    best_point = list(x_best)
    best_value = None
    best_score = -float('inf')

    def record(point, score, actual):
        nonlocal best_point, best_value, best_score
        if score > best_score:
            best_point = list(point)
            best_value = actual
            best_score = score

    f_actual, f_score, _, _ = evaluate(x_best, coeffs, penalty_coef)
    evaluations += 1
    record(x_best, f_score, f_actual)

    while step[0] > eps or step[1] > eps:
        iterations += 1
        base = list(x_best)
        base_actual = f_actual
        base_score = f_score
        exploratory = list(base)
        exploratory_score = base_score
        exploratory_actual = base_actual
        probes = []

        for dx, dy in DIRECTIONS:
            trial = [exploratory[0] + dx * step[0], exploratory[1] + dy * step[1]]
            trial = [max(0.0, trial[0]), max(0.0, trial[1])]
            trial_actual, trial_score, _, trial_feasible = evaluate(
                trial, coeffs, penalty_coef)
            evaluations += 1
            probes.append({
                'x1': trial[0],
                'x2': trial[1],
                'F': trial_actual,
                'score': trial_score,
                'feasible': trial_feasible,
            })
            record(trial, trial_score, trial_actual)

            if trial_score > exploratory_score:
                exploratory = list(trial)
                exploratory_score = trial_score
                exploratory_actual = trial_actual

        if exploratory_score <= base_score:
            step = [value * alpha for value in step]
            trace.append({
                'iteration': iterations,
                'type': 'shrink',
                'from_point': base,
                'to_point': base,
                'value_before': base_actual,
                'value_after': base_actual,
                'step_sizes': list(step),
                'probes': probes.copy(),
            })
            continue

        x_best = list(exploratory)
        f_actual = exploratory_actual
        f_score = exploratory_score
        trace.append({
            'iteration': iterations,
            'type': 'exploratory',
            'from_point': base,
            'to_point': exploratory,
            'value_before': base_actual,
            'value_after': exploratory_actual,
            'step_sizes': list(step),
            'probes': probes.copy(),
        })

        pattern = [exploratory[i] + (exploratory[i] - base[i]) for i in range(2)]
        pattern = [max(0.0, pattern[0]), max(0.0, pattern[1])]
        pattern_actual, pattern_score, _, pattern_feasible = evaluate(
            pattern, coeffs, penalty_coef)
        evaluations += 1
        record(pattern, pattern_score, pattern_actual)

        trace.append({
            'iteration': iterations,
            'type': 'pattern',
            'from_point': exploratory,
            'to_point': pattern,
            'value_before': exploratory_actual,
            'value_after': pattern_actual,
            'step_sizes': list(step),
            'probes': [{
                'x1': pattern[0],
                'x2': pattern[1],
                'F': pattern_actual,
                'score': pattern_score,
                'feasible': pattern_feasible,
            }],
        })

        if pattern_score > exploratory_score:
            x_best = list(pattern)
            f_actual = pattern_actual
            f_score = pattern_score
        else:
            step = [value * alpha for value in step]
            trace.append({
                'iteration': iterations,
                'type': 'shrink',
                'from_point': exploratory,
                'to_point': exploratory,
                'value_before': exploratory_actual,
                'value_after': exploratory_actual,
                'step_sizes': list(step),
                'probes': [],
            })

    if best_value is None:
        best_value = f_actual

    return {
        'best_point': best_point,
        'best_value': best_value,
        'evaluations': evaluations,
        'time_ms': (time.perf_counter() - start) * 1000,
        'iterations': iterations,
        'trace': trace,
    }
