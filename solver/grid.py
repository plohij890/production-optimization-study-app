"""Метод сетки: полный перебор узлов с отсечением недопустимых точек."""

import math
import time

from solver.utils import objective_sign

MAX_TRACE_POINTS = 5000


def _axis_values(start, stop, h):
    """Возвращает равномерные значения от start до stop с шагом h."""
    count = int(math.floor((stop - start) / h + 1e-9))
    return [start + index * h for index in range(count + 1)]


def _is_feasible(x1, x2, constraints):
    """Проверяет допустимость точки без создания промежуточных структур."""
    if x1 < 0 or x2 < 0:
        return False
    for constraint in constraints:
        if constraint["a1"] * x1 + constraint["a2"] * x2 > constraint["b"] + 1e-9:
            return False
    return True


def solve_grid(coeffs, h, ranges, compact=True):
    """Ищет максимум или минимум перебором точек сетки с шагом h."""
    start_time = time.perf_counter()
    (x1_min, x1_max), (x2_min, x2_max) = ranges
    x1_values = _axis_values(x1_min, x1_max, h)
    x2_values = _axis_values(x2_min, x2_max, h)

    constraints = coeffs.get('constraints') or []
    c1 = coeffs.get('c1', 0)
    c2 = coeffs.get('c2', 0)
    sense = objective_sign(coeffs.get('objective'))

    total_count = len(x1_values) * len(x2_values)
    best_point = [0.0, 0.0]
    best_value = None
    best_score = -float('inf')

    all_points = []
    best_history = []
    feasible_count = 0
    index = 0
    stride = 1

    for x1 in x1_values:
        for x2 in x2_values:
            index += 1
            f = c1 * x1 + c2 * x2
            feasible = _is_feasible(x1, x2, constraints)

            if feasible:
                feasible_count += 1
                score = sense * f
                if best_value is None or score > best_score:
                    best_score = score
                    best_value = f
                    best_point = [x1, x2]
                    best_history.append({'i': index, 'x1': x1, 'x2': x2, 'F': f})

            if not compact or feasible:
                sample_index = feasible_count if compact else index
                if sample_index % stride == 0:
                    all_points.append({'x1': x1, 'x2': x2, 'F': f, 'feasible': feasible})
                    if len(all_points) > MAX_TRACE_POINTS:
                        all_points = all_points[::2]
                        stride *= 2

    if feasible_count == 0:
        raise ValueError(
            "Ни одна точка сетки не удовлетворяет ограничениям. "
            "Увеличьте шаг, измените диапазоны перебора или проверьте задачу.")

    return {
        "best_point": best_point,
        "best_value": best_value,
        "evaluations": total_count,
        "time_ms": (time.perf_counter() - start_time) * 1000,
        "feasible_count": feasible_count,
        "total_count": total_count,
        "trace": {"all_points": all_points, "best_history": best_history}
    }
