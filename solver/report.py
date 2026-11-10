"""Текстовое описание решения для человекочитаемого PDF-отчёта."""

from solver.sensitivity import (
    apply_equipment_delta,
    apply_income_delta,
    compute_shadow_price,
)
from solver.simplex import solve_simplex
from solver.utils import objective_sign

METHOD_INFO = {
    'simplex': {
        'title': 'Симплекс-метод',
        'description': (
            'Метод выполняет направленный перебор вершин допустимого '
            'многогранника. На каждом шаге выбирается переменная, изменение '
            'которой улучшает целевую функцию с учётом выбранного направления, '
            'и пересчитывается симплекс-таблица. Процесс завершается, когда '
            'в целевой строке не остаётся коэффициентов, улучшающих решение, — '
            'это условие оптимальности. Результат является точным для задачи '
            'линейного программирования.'
        ),
    },
    'grid': {
        'title': 'Метод прямого перебора по сетке',
        'description': (
            'Метод строит равномерную сетку с заданным шагом в диапазонах '
            'изменения переменных, проверяет ограничения в каждом узле и выбирает '
            'допустимый узел с лучшим значением целевой функции с учётом '
            'выбранного направления. Точность результата ограничена шагом сетки: '
            'чем меньше шаг, тем ближе найденное решение к точному.'
        ),
    },
    'hooke': {
        'title': 'Метод Хука–Дживса',
        'description': (
            'Метод сочетает исследующий поиск по координатным направлениям с '
            'ускоряющим поиском по образцу: после удачного шага направление '
            'повторяется с увеличенным смещением, а при отсутствии улучшений шаг '
            'дробится. Поиск прекращается, когда шаг становится меньше заданной '
            'точности eps. Ограничения учитываются через штрафную функцию.'
        ),
    },
}

DEFAULT_INFO = {
    'title': 'Численный метод',
    'description': 'Решение получено выбранным численным методом оптимизации.',
}


def format_number(value, digits=4):
    """Форматирует число без лишних нулей; None превращает в прочерк."""
    if value is None:
        return '—'
    number = float(value)
    if abs(number - round(number)) < 1e-9:
        return str(int(round(number)))
    return f"{number:.{digits}f}".rstrip('0').rstrip('.')


def _plural(value, one, few, many):
    """Склоняет существительное по числу (1 корпус, 2 корпуса, 5 корпусов)."""
    count = abs(int(round(float(value))))
    if count % 10 == 1 and count % 100 != 11:
        return one
    if 2 <= count % 10 <= 4 and not 12 <= count % 100 <= 14:
        return few
    return many


def describe_settings(method, params):
    """Описывает параметры расчёта обычными словами."""
    params = params or {}
    if method == 'grid':
        h = params.get('h')
        if h is None:
            return ''
        return f"Параметры расчёта: шаг сетки h = {format_number(h)}."
    if method == 'hooke':
        x0 = list(params.get('x0') or [0.0, 0.0])
        while len(x0) < 2:
            x0.append(0.0)
        return (
            'Параметры расчёта: начальная точка '
            f"({format_number(x0[0])}; {format_number(x0[1])}), "
            f"начальный шаг h0 = {format_number(params.get('h0'))}, "
            f"коэффициент дробления шага alpha = {format_number(params.get('alpha'))}, "
            f"точность eps = {format_number(params.get('eps'))}."
        )
    return ''


def describe_result(point, value, objective='max'):
    """Формулирует результат решения в виде связного текста."""
    x1, x2 = point[0], point[1]
    if objective == 'min':
        value_text = (
            f"Минимальное значение целевой функции при этом составит "
            f"{format_number(value)} ден. ед."
        )
    else:
        value_text = (
            f"Максимальный ежедневный доход при этом составит "
            f"{format_number(value)} ден. ед."
        )
    return (
        f"Оптимальный план выпуска: {format_number(x1)} "
        f"{_plural(x1, 'корпус', 'корпуса', 'корпусов')} усилителя и "
        f"{format_number(x2)} {_plural(x2, 'корпус', 'корпуса', 'корпусов')} "
        f"приёмника в день. {value_text}"
    )


def constraint_checks(coeffs, point):
    """Проверяет, как оптимальный план использует каждый ресурс."""
    x1, x2 = point[0], point[1]
    checks = []
    for index, constraint in enumerate(coeffs.get('constraints') or [], start=1):
        usage = constraint['a1'] * x1 + constraint['a2'] * x2
        available = constraint['b']
        slack = available - usage
        if slack <= 1e-6:
            summary = 'ресурс используется полностью (дефицитный)'
        else:
            summary = f"остаётся запас {format_number(slack)}"
        checks.append({
            'name': constraint.get('name') or f"Ресурс {index}",
            'unit': constraint.get('unit') or '',
            'usage': format_number(usage),
            'available': format_number(available),
            'slack': format_number(slack),
            'summary': summary,
        })
    return checks


def _solve_or_none(coeffs):
    """Решает задачу симплекс-методом, возвращая None при невозможности."""
    try:
        return solve_simplex(coeffs)
    except ValueError:
        return None


def sensitivity_analysis(coeffs):
    """Считает, как изменение времени и дохода влияет на оптимальный план.

    Возвращает None, если задача не решается симплекс-методом.
    """
    base = _solve_or_none(coeffs)
    if base is None:
        return None

    sense = objective_sign(coeffs.get('objective'))
    base_value = base['best_value']
    analysis = {
        'base_F': base_value,
        'objective': 'min' if sense < 0 else 'max',
        'equipment': None,
        'income_plus': None,
        'income_minus': None,
    }

    constraints = coeffs.get('constraints') or []
    if constraints:
        faster = _solve_or_none(apply_equipment_delta(coeffs, -10))
        if faster is not None:
            gain = faster['best_value'] - base_value
            benefit = sense * gain
            analysis['equipment'] = {
                'F_new': faster['best_value'],
                'gain': gain,
                'benefit': benefit,
                'shadow_price': sense * compute_shadow_price(
                    base_value, faster['best_value'], -10, constraints[0]['b']),
                'allowed_cost_100': max(benefit, 0.0) * 100,
            }

    for key, delta in (('income_plus', 10), ('income_minus', -10)):
        modified = _solve_or_none(apply_income_delta(coeffs, delta))
        if modified is not None:
            analysis[key] = {
                'F_new': modified['best_value'],
                'gain': modified['best_value'] - base_value,
            }

    return analysis


def describe_conclusion(method_title, value, checks, objective='max'):
    """Формулирует краткий вывод по решению."""
    if objective == 'min':
        value_text = (
            f"Минимальное значение целевой функции составляет "
            f"{format_number(value)} ден. ед.")
    else:
        value_text = (
            f"Максимальный ежедневный доход составляет "
            f"{format_number(value)} ден. ед.")
    parts = [
        f"Задача решена методом «{method_title}».",
        value_text,
    ]
    deficit = [check['name'] for check in checks
               if 'дефицитный' in check['summary']]
    if not checks:
        parts.append(
            "Ограничения не заданы, поэтому план ограничен только "
            "неотрицательностью переменных.")
    elif deficit:
        parts.append("Полностью используются ресурсы: " + ", ".join(deficit) + ".")
        if objective == 'min':
            parts.append(
                "Именно они ограничивают дальнейшее улучшение целевой функции: "
                "увеличение их запаса или снижение расхода позволяет улучшить план.")
        else:
            parts.append(
                "Именно они ограничивают дальнейший рост дохода: увеличение их "
                "запаса или снижение расхода позволяет улучшить план.")
    else:
        if objective == 'min':
            parts.append(
                "Все ограничения выполняются с запасом, поэтому целевую функцию "
                "можно улучшить, изменив коэффициенты задачи.")
        else:
            parts.append(
                "Все ограничения выполняются с запасом, поэтому доход можно "
                "увеличить, повысив доход на единицу продукции.")
    return ' '.join(parts)


def build_report(method, coeffs, point, value, params=None):
    """Собирает контекст для PDF-отчёта: описание метода, результат и проверки."""
    info = METHOD_INFO.get(method, DEFAULT_INFO)
    objective = 'min' if coeffs.get('objective') == 'min' else 'max'
    checks = constraint_checks(coeffs, point)
    return {
        'method': method,
        'objective': objective,
        'method_title': info['title'],
        'method_description': info['description'],
        'settings_text': describe_settings(method, params or {}),
        'result_text': describe_result(point, value, objective),
        'checks': checks,
        'conclusion_text': describe_conclusion(
            info['title'], value, checks, objective),
        'sensitivity': sensitivity_analysis(coeffs),
    }
