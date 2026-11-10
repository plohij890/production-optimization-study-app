"""Построение математической модели из «человеческих» входных данных.

Пользователь заполняет понятные поля (доход за продукт, доступные ресурсы,
расход ресурса на каждый продукт), а этот модуль превращает их в стандартный
набор коэффициентов для солверов:

    F = c1*x1 + c2*x2 -> max (или min)
    a1*x1 + a2*x2 <= b  для каждого ресурса
    x1, x2 >= 0
"""

from solver.utils import parse_objective

MAX_RESOURCES = 10


def _as_number(value, field):
    """Приводит значение к числу и проверяет его корректность.

    Возвращает float. При ошибке — ValueError с русским сообщением.
    """
    try:
        num = float(value)
    except (TypeError, ValueError):
        raise ValueError(f"Поле «{field}» должно быть числом")
    if num != num or num in (float('inf'), float('-inf')):
        raise ValueError(f"Поле «{field}» должно быть конечным числом")
    return num


def _fmt(value):
    """Форматирует число для LaTeX/текста без лишних нулей."""
    num = float(value)
    if num == int(num):
        return str(int(num))
    return ('%.6f' % num).rstrip('0').rstrip('.')


def build_coeffs_from_human(data):
    """Строит стандартные coeffs из человеческого описания задачи.

    Ожидаемая структура входных данных:

        {
          "c1": 1.0, "c2": 3.0,
          "objective": "max" | "min",
          "resources": [
            {"name": "...", "unit": "...", "available": 24,
             "usage1": 0.02, "usage2": 0.04},
            ...
          ]
        }

    Возвращает словарь coeffs с полями c1, c2 и constraints (для каждого
    ресурса сохраняются name и unit для отображения).
    """
    if not isinstance(data, dict):
        raise ValueError("Ожидается словарь с исходными данными")

    c1 = _as_number(data.get('c1'), 'доход за первый продукт (c1)')
    c2 = _as_number(data.get('c2'), 'доход за второй продукт (c2)')
    if c1 < 0 or c2 < 0:
        raise ValueError("Доход за продукт не может быть отрицательным")
    objective = parse_objective(data.get('objective'))

    resources = data.get('resources')
    if not isinstance(resources, list) or len(resources) == 0:
        raise ValueError("Нужно указать хотя бы один ресурс")
    if len(resources) > MAX_RESOURCES:
        raise ValueError(f"Слишком много ресурсов: максимум {MAX_RESOURCES}")

    constraints = []
    for idx, res in enumerate(resources, start=1):
        if not isinstance(res, dict):
            raise ValueError(f"Ресурс №{idx} должен быть описан словарём")

        name = res.get('name') or f"Ресурс {idx}"
        unit = res.get('unit') or ''

        available = _as_number(res.get('available'), f"доступное количество ресурса «{name}»")
        usage1 = _as_number(res.get('usage1'), f"расход ресурса «{name}» на первый продукт")
        usage2 = _as_number(res.get('usage2'), f"расход ресурса «{name}» на второй продукт")

        if available <= 0:
            raise ValueError(f"Доступное количество ресурса «{name}» должно быть больше нуля")
        if usage1 < 0 or usage2 < 0:
            raise ValueError(f"Расход ресурса «{name}» не может быть отрицательным")
        if usage1 == 0 and usage2 == 0:
            raise ValueError(f"Ресурс «{name}» не расходуется ни на один продукт")

        constraints.append({
            "a1": usage1,
            "a2": usage2,
            "b": available,
            "name": name,
            "unit": unit,
        })

    return {
        "c1": c1,
        "c2": c2,
        "objective": objective,
        "constraints": constraints,
    }


def _direction(coeffs):
    """Возвращает направление оптимизации для текста модели."""
    return 'min' if coeffs.get('objective') == 'min' else 'max'


def build_latex(coeffs):
    """LaTeX-представление модели для отображения через MathJax."""
    direction = _direction(coeffs)
    lines = [
        "F = %s x_1 + %s x_2 \\to \\%s"
        % (_fmt(coeffs['c1']), _fmt(coeffs['c2']), direction)
    ]
    for con in coeffs['constraints']:
        lines.append("%s x_1 + %s x_2 \\le %s" % (_fmt(con['a1']), _fmt(con['a2']), _fmt(con['b'])))
    lines.append("x_1, x_2 \\ge 0")
    return "\n".join(lines)


def build_model_text(coeffs):
    """Та же модель в обычном текстовом виде."""
    lines = [
        "F = %s*x1 + %s*x2 -> %s"
        % (_fmt(coeffs['c1']), _fmt(coeffs['c2']), _direction(coeffs))
    ]
    for con in coeffs['constraints']:
        label = con.get('name')
        suffix = f"   ({label})" if label else ""
        lines.append("%s*x1 + %s*x2 <= %s%s" % (_fmt(con['a1']), _fmt(con['a2']), _fmt(con['b']), suffix))
    lines.append("x1, x2 >= 0")
    return "\n".join(lines)
