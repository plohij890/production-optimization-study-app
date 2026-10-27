"""Табличный симплекс-метод для задачи линейного программирования.

Задача:
    F = c1*x1 + c2*x2 -> max
    a11*x1 + a12*x2 <= b1
    a21*x1 + a22*x2 <= b2
    x1, x2 >= 0

Приведение к стандартной форме выполняется через slack-переменные:
    a11*x1 + a12*x2 + s1 = b1
    a21*x1 + a22*x2 + s2 = b2
    Z = c1*x1 + c2*x2

Табличная форма содержит (n + m + 1) столбцов: n переменных решения,
m slack-переменных и столбец RHS. Количество строк: m ограничений + z-строка.
"""

import time

from solver.utils import DEFAULT_CONSTRAINTS

# Допуск для сравнения коэффициентов (устойчивость к погрешностям float).
EPS = 1e-9


def _to_integer_row(a1, a2, b):
    """Приводит строку ограничения к целочисленному виду.

    Если коэффициенты дробные (например, 0.02 и 0.04), домножаем строку
    на подходящую степень десяти, чтобы получить целые числа. Это повышает
    устойчивость вычислений и делает вывод читаемым.
    """
    vals = [float(a1), float(a2), float(b)]
    if all(abs(v - round(v)) < 1e-9 for v in vals):
        return [float(round(v)) for v in vals]

    factor = 10.0
    for _ in range(9):  # до 1e9
        if all(abs(v * factor - round(v * factor)) < 1e-6 for v in vals):
            return [v * factor for v in vals]
        factor *= 10.0
    # Не удалось привести к целым — возвращаем исходные значения.
    return vals


def _extract_point(tableau, m, n):
    """Извлекает значения переменных решения из финальной таблицы.

    Каждой строке соответствует одна базисная переменная. Если ею оказалась
    переменная решения (x1 или x2), её значение равно RHS этой строки.
    """
    point = [0.0] * n
    for i in range(m):
        for j in range(n):
            # Базисная переменная строки: столбец является единичным вектором.
            if abs(tableau[i][j] - 1.0) < 1e-7 and all(
                abs(tableau[k][j]) < 1e-7 for k in range(m) if k != i
            ):
                point[j] = tableau[i][-1]
                break
    return point


def solve_simplex(coeffs, max_iterations=100):
    """Решает задачу максимизации табличным симплекс-методом.

    coeffs: {"c1", "c2", "constraints": [{"a1", "a2", "b"}, ...]}

    Возвращает словарь с оптимальной точкой, значением F, числом итераций
    (пивотов) и трассировкой всех промежуточных таблиц.
    """
    start_time = time.perf_counter()

    c = [float(coeffs.get('c1', 0.0)), float(coeffs.get('c2', 0.0))]

    raw_constraints = coeffs.get('constraints')
    if raw_constraints is None:
        raw_constraints = DEFAULT_CONSTRAINTS

    constraints = []
    for con in raw_constraints:
        constraints.append(_to_integer_row(con.get('a1', 0.0),
                                           con.get('a2', 0.0),
                                           con.get('b', 0.0)))

    n = 2                      # число переменных решения (x1, x2)
    m = len(constraints)       # число ограничений (= число slack-переменных)
    if m == 0:
        raise ValueError("Для симплекс-метода нужно хотя бы одно ограничение")

    # Заголовки столбцов: переменные решения + slack-переменные.
    variables = [f"x{i + 1}" for i in range(n)] + [f"s{i + 1}" for i in range(m)]

    # Начальная таблица: построчно ограничения + z-строка.
    tableau = []
    for i, (a1, a2, b) in enumerate(constraints):
        row = [a1, a2] + [0.0] * m + [b]
        row[n + i] = 1.0       # slack-переменная входит в базис с единицей
        tableau.append(row)
    # z-строка: коэффициенты берём со знаком минус (критерий оптимальности).
    z_row = [-c[0], -c[1]] + [0.0] * m + [0.0]
    tableau.append(z_row)

    # Начальный базис — slack-переменные.
    basis = [f"s{i + 1}" for i in range(m)]

    trace = []

    def snapshot(entering, leaving, pivot_row, pivot_col):
        """Снимок текущего состояния таблицы (до выполнения пивота)."""
        return {
            "iteration": len(trace),
            "basis": list(basis),
            "tableau": [list(row) for row in tableau],
            "variables": list(variables),
            "entering": entering,
            "leaving": leaving,
            "pivot_row": pivot_row,
            "pivot_col": pivot_col,
            "objective": tableau[m][-1],
        }

    pivots = 0
    while pivots < max_iterations:
        # 1. Входящая переменная — столбец с наиболее отрицательным
        #    коэффициентом z-строки.
        pivot_col = -1
        min_val = -EPS
        for j in range(n + m):
            if tableau[m][j] < min_val:
                min_val = tableau[m][j]
                pivot_col = j
        if pivot_col == -1:
            break  # отрицательных коэффициентов нет — оптимум достигнут

        # 2. Выходящая переменная — минимальное отношение b_i / a_ij
        #    среди положительных элементов опорного столбца.
        pivot_row = -1
        best_ratio = float('inf')
        for i in range(m):
            a = tableau[i][pivot_col]
            if a > EPS:
                ratio = tableau[i][-1] / a
                if ratio < best_ratio - EPS:
                    best_ratio = ratio
                    pivot_row = i
        if pivot_row == -1:
            # В столбце нет положительных элементов — задача неограничена.
            raise ValueError("Задача неограничена: целевая функция не имеет максимума")

        entering = variables[pivot_col]
        leaving = basis[pivot_row]
        trace.append(snapshot(entering, leaving, pivot_row, pivot_col))

        # 3. Пивот: нормируем опорную строку и обнуляем столбец в остальных.
        pivot = tableau[pivot_row][pivot_col]
        tableau[pivot_row] = [v / pivot for v in tableau[pivot_row]]
        for i in range(m + 1):
            if i == pivot_row:
                continue
            factor = tableau[i][pivot_col]
            if abs(factor) > EPS:
                tableau[i] = [
                    tableau[i][k] - factor * tableau[pivot_row][k]
                    for k in range(len(tableau[i]))
                ]
            else:
                tableau[i][pivot_col] = 0.0
        basis[pivot_row] = entering
        pivots += 1

    # 4. Извлекаем решение из финальной таблицы.
    point = _extract_point(tableau, m, n)
    best_value = tableau[m][-1]

    result = {
        "best_point": [point[0], point[1]],
        "best_value": best_value,
        "iterations": pivots,
        "evaluations": pivots,   # число пивотов
        "time_ms": (time.perf_counter() - start_time) * 1000,
        "trace": {
            "iterations": trace,
            "final_tableau": [list(row) for row in tableau],
            "final_basis": list(basis),
        },
    }
    return result
