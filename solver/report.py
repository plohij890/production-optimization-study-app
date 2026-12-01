"""Текстовое описание решения для человекочитаемого PDF-отчёта."""

from solver.sensitivity import (
    apply_equipment_delta,
    apply_income_delta,
    compute_shadow_price,
    payback_days,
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


def _signed(value, digits=2):
    """Форматирует число со знаком «+» или «-»."""
    text = format_number(abs(value), digits)
    if value > 1e-9:
        return '+' + text
    if value < -1e-9:
        return '-' + text
    return text


def _percent_change(base, value):
    """Считает изменение в процентах от базового значения."""
    if not base:
        return 0.0
    return (value - base) / abs(base) * 100.0


def _plan_sentence(base_point, point):
    """Описывает изменение оптимального плана выпуска."""
    base_x1, base_x2 = base_point
    x1, x2 = point
    text = (
        f"оптимальный план выпуска: x1 = {format_number(x1, 2)} "
        f"(было {format_number(base_x1, 2)}), "
        f"x2 = {format_number(x2, 2)} (было {format_number(base_x2, 2)})")
    if abs(x1 - base_x1) <= 1e-9 and abs(x2 - base_x2) <= 1e-9:
        return text + '; структура плана не изменилась.'
    return text + '; структура плана изменилась.'


def _revenue_sentence(base_value, value, objective):
    """Описывает изменение ежедневной выручки (или затрат)."""
    sense = -1 if objective == 'min' else 1
    delta = value - base_value
    percent = _percent_change(base_value, value)
    if abs(delta) <= 1e-9:
        if objective == 'min':
            return (f"затраты не изменятся и составят "
                    f"{format_number(value, 2)} ден. ед.")
        return (f"ежедневная выручка не изменится и составит "
                f"{format_number(value, 2)} ден. ед.")
    improvement = sense * delta > 0
    if objective == 'min':
        noun = 'затраты'
        verb = 'снизятся' if improvement else 'вырастут'
    else:
        noun = 'ежедневная выручка'
        verb = 'вырастет' if improvement else 'снизится'
    return (
        f"{noun} {verb} с {format_number(base_value, 2)} до "
        f"{format_number(value, 2)} ден. ед. "
        f"(изменение {_signed(delta)} ден. ед., {_signed(percent)} %).")


def _change_verb(delta, form='neuter'):
    """Возвращает глагол изменения в нужной форме рода/числа."""
    forms = {
        'neuter': ('увеличилось', 'уменьшилось'),
        'masculine': ('увеличился', 'уменьшился'),
        'plural': ('увеличились', 'уменьшились'),
    }
    increase, decrease = forms.get(form, forms['neuter'])
    if delta > 1e-9:
        return increase
    if delta < -1e-9:
        return decrease
    unchanged = {
        'neuter': 'не изменилось',
        'masculine': 'не изменился',
        'plural': 'не изменились',
    }
    return unchanged.get(form, unchanged['neuter'])


def describe_sensitivity_scenario(kind, base_point, base_value, scenario,
                                  objective='max', shadow_price=None,
                                  allowed_cost_100=None,
                                  modernization_cost=None, payback=None,
                                  delta_equip=0.0, delta_income=0.0):
    """Формулирует понятный вывод по одному сценарию анализа.

    kind: 'equipment' (изменение времени), 'income' (изменение дохода)
    или 'combined' (оба изменения сразу).
    """
    point = scenario.get('point') or base_point
    value = scenario.get('F_new', base_value)
    sentence = _plan_sentence(base_point, point)
    revenue = _revenue_sentence(base_value, value, objective)

    parts = []
    if kind == 'equipment':
        if abs(delta_equip) <= 1e-9:
            parts.append("Время изготовления каждого изделия не изменялось.")
        else:
            parts.append(
                f"Время изготовления каждого изделия {_change_verb(delta_equip)} "
                f"на {format_number(abs(delta_equip), 2)} %.")
    elif kind == 'income':
        noun = ('Затраты на единицу продукции' if objective == 'min'
                else 'Доход от продажи каждого изделия')
        form = 'plural' if objective == 'min' else 'masculine'
        if abs(delta_income) <= 1e-9:
            unchanged = 'не изменялись' if objective == 'min' else 'не изменялся'
            parts.append(f"{noun} {unchanged}.")
        else:
            parts.append(
                f"{noun} {_change_verb(delta_income, form)} "
                f"на {format_number(abs(delta_income), 2)} %.")
    else:
        changes = []
        if abs(delta_equip) > 1e-9:
            changes.append(
                f"время изготовления {_change_verb(delta_equip)} "
                f"на {format_number(abs(delta_equip), 2)} %")
        if abs(delta_income) > 1e-9:
            income_verb = _change_verb(
                delta_income, 'plural' if objective == 'min' else 'masculine')
            income_noun = ('расходы на единицу продукции'
                           if objective == 'min' else 'доход от продажи')
            changes.append(
                f"{income_noun} {income_verb} "
                f"на {format_number(abs(delta_income), 2)} %")
        parts.append("Одновременно изменились условия: " + ', '.join(changes) + '.')

    parts.append(sentence[0].upper() + sentence[1:])
    parts.append(revenue[0].upper() + revenue[1:])

    if shadow_price is not None:
        parts.append(
            f"Теневая цена часа оборудования равна "
            f"{format_number(shadow_price, 2)} ден. ед./ч.")
    if allowed_cost_100 is not None:
        if allowed_cost_100 > 1e-9:
            parts.append(
                f"Допустимая стоимость модернизации, которая окупится за 100 "
                f"дней работы, составляет "
                f"{format_number(allowed_cost_100, 2)} ден. ед.")
        else:
            parts.append(
                "Дополнительного дохода модернизация не приносит, поэтому её "
                "допустимая стоимость равна нулю.")
    if modernization_cost is not None and payback is not None:
        text = (
            f"При стоимости модернизации "
            f"{format_number(modernization_cost, 2)} ден. ед. она окупится за "
            f"{format_number(payback, 2)} дн.")
        if payback <= 100:
            text += " Это укладывается в 100 дней, поэтому модернизация выгодна."
        else:
            text += (" Это больше 100 дней, поэтому за 100 дней модернизация "
                     "не окупится.")
        parts.append(text)
    elif modernization_cost is not None and payback is None:
        parts.append(
            "Прироста дохода от модернизации нет, поэтому её стоимость "
            "не окупится.")

    return ' '.join(parts)


def sensitivity_verdict(base_point, scenarios):
    """Формулирует общий вывод об устойчивости оптимального плана."""
    for scenario in scenarios:
        if not scenario:
            continue
        point = scenario.get('point') or base_point
        if (abs(point[0] - base_point[0]) > 1e-9
                or abs(point[1] - base_point[1]) > 1e-9):
            return (
                "Вывод: оптимальный план чувствителен к изменению условий — "
                "структура выпуска продукции меняется.")
    return (
        "Вывод: оптимальный план устойчив — структура выпуска продукции "
        "не меняется, изменяется только значение целевой функции.")


def _make_scenario(coeffs, sense, base, delta_equip=0.0, delta_income=0.0):
    """Пересчитывает задачу с заданными изменениями и собирает сценарий."""
    modified_coeffs = coeffs
    if abs(delta_equip) > 1e-12:
        modified_coeffs = apply_equipment_delta(modified_coeffs, delta_equip)
    if abs(delta_income) > 1e-12:
        modified_coeffs = apply_income_delta(modified_coeffs, delta_income)
    result = _solve_or_none(modified_coeffs)
    if result is None:
        return None
    gain = result['best_value'] - base['best_value']
    return {
        'F_new': result['best_value'],
        'point': list(result['best_point']),
        'gain': gain,
        'benefit': sense * gain,
        'delta_x1': result['best_point'][0] - base['best_point'][0],
        'delta_x2': result['best_point'][1] - base['best_point'][1],
        'delta_equip': delta_equip,
        'delta_income': delta_income,
    }


def sensitivity_analysis(coeffs, delta_equip=-10.0, delta_income=None,
                         modernization_cost=None):
    """Считает, как изменение времени и дохода влияет на оптимальный план.

    По умолчанию воспроизводит вопросы задания: снижение времени на 10 %
    и изменение дохода на ±10 %. Если ``delta_income`` задан числом,
    считается ровно это изменение. Возвращает None, если задача не
    решается симплекс-методом.
    """
    base = _solve_or_none(coeffs)
    if base is None:
        return None

    sense = objective_sign(coeffs.get('objective'))
    objective = 'min' if sense < 0 else 'max'
    base_value = base['best_value']
    base_point = list(base['best_point'])
    constraints = coeffs.get('constraints') or []

    analysis = {
        'base_F': base_value,
        'base_point': base_point,
        'objective': objective,
        'delta_equip': delta_equip,
        'delta_income': delta_income,
        'modernization_cost': modernization_cost,
        'payback_days': None,
        'equipment': None,
        'income_plus': None,
        'income_minus': None,
        'income': None,
        'conclusions': [],
        'verdict': '',
        'summary': '',
    }

    if constraints and abs(delta_equip) > 1e-9:
        faster = _make_scenario(coeffs, sense, base, delta_equip, 0.0)
        if faster is not None:
            price = sense * compute_shadow_price(
                base_value, faster['F_new'], delta_equip, constraints[0]['b'])
            allowed = max(faster['benefit'], 0.0) * 100.0
            payback = payback_days(faster['benefit'], modernization_cost)
            faster['shadow_price'] = price
            faster['allowed_cost_100'] = allowed
            faster['text'] = describe_sensitivity_scenario(
                'equipment', base_point, base_value, faster, objective,
                shadow_price=price, allowed_cost_100=allowed,
                modernization_cost=modernization_cost, payback=payback,
                delta_equip=delta_equip)
            analysis['equipment'] = faster
            analysis['payback_days'] = payback
            analysis['conclusions'].append(faster['text'])

    if delta_income is None:
        for key, delta in (('income_plus', 10.0), ('income_minus', -10.0)):
            modified = _make_scenario(coeffs, sense, base, 0.0, delta)
            if modified is not None:
                modified['text'] = describe_sensitivity_scenario(
                    'income', base_point, base_value, modified, objective,
                    delta_income=delta)
                analysis[key] = modified
                analysis['conclusions'].append(modified['text'])
    elif abs(delta_income) > 1e-9:
        modified = _make_scenario(coeffs, sense, base, 0.0, delta_income)
        if modified is not None:
            modified['text'] = describe_sensitivity_scenario(
                'income', base_point, base_value, modified, objective,
                delta_income=delta_income)
            analysis['income'] = modified
            analysis['conclusions'].append(modified['text'])

    if not analysis['conclusions']:
        analysis['conclusions'].append(
            "Условия задачи не изменялись, поэтому оптимальный план "
            "остаётся прежним.")
    analysis['verdict'] = sensitivity_verdict(
        base_point,
        [analysis['equipment'], analysis['income'],
         analysis['income_plus'], analysis['income_minus']])
    analysis['summary'] = ' '.join(
        analysis['conclusions'] + [analysis['verdict']])
    if modernization_cost is not None:
        try:
            analysis['modernization_cost'] = float(modernization_cost)
        except (TypeError, ValueError):
            analysis['modernization_cost'] = None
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


def build_report(method, coeffs, point, value, params=None,
                 include_sensitivity=True, delta_equip=-10.0,
                 delta_income=None, modernization_cost=None):
    """Собирает контекст для PDF-отчёта: описание метода, результат и проверки.

    ``include_sensitivity`` управляет разделом анализа чувствительности:
    отчёты из решателя его не содержат, отчёты из раздела анализа — содержат.
    """
    info = METHOD_INFO.get(method, DEFAULT_INFO)
    objective = 'min' if coeffs.get('objective') == 'min' else 'max'
    checks = constraint_checks(coeffs, point)
    sensitivity = None
    if include_sensitivity:
        sensitivity = sensitivity_analysis(
            coeffs, delta_equip=delta_equip, delta_income=delta_income,
            modernization_cost=modernization_cost)
    return {
        'method': method,
        'objective': objective,
        'show_sensitivity': bool(include_sensitivity),
        'method_title': info['title'],
        'method_description': info['description'],
        'settings_text': describe_settings(method, params or {}),
        'result_text': describe_result(point, value, objective),
        'checks': checks,
        'conclusion_text': describe_conclusion(
            info['title'], value, checks, objective),
        'sensitivity': sensitivity,
    }
