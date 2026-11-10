"""CSV-файл сессии: сохранение и восстановление параметров расчёта.

Файл устроен как таблица с четырьмя столбцами (section, field, index, value),
поэтому его можно открыть в Excel или LibreOffice и прочитать без специальных
инструментов. Секции:

    meta        — служебные поля (формат, версия, метод расчёта);
    task        — коэффициенты целевой функции c1, c2 и направление (max/min);
    constraint  — ограничения; index — номер ограничения, field — a1/a2/b/name/unit;
    params      — параметры выбранного метода (h, x0, h0, alpha, eps и т. п.).

Файл предназначен только для обмена внутри приложения: при загрузке расчёт
выполняется заново теми же параметрами.
"""

import csv
import io
import math

from solver.utils import parse_coeffs

SESSION_FORMAT = 'optimization-session'
SESSION_VERSION = '1'
METHODS = ('grid', 'hooke', 'simplex')
HEADER = ('section', 'field', 'index', 'value')


def _number(value, field):
    """Приводит значение из файла сессии к конечному числу."""
    try:
        number = float(value)
    except (TypeError, ValueError):
        raise ValueError(f"Поле «{field}» в файле сессии должно быть числом") from None
    if not math.isfinite(number):
        raise ValueError(f"Поле «{field}» в файле сессии должно быть конечным числом")
    return number


def _flag(value, field, default=True):
    """Разбирает логическое значение из файла сессии."""
    if value is None or str(value).strip() == '':
        return default
    text = str(value).strip().lower()
    if text in ('1', 'true', 'yes', 'on'):
        return True
    if text in ('0', 'false', 'no', 'off'):
        return False
    raise ValueError(f"Поле «{field}» в файле сессии должно быть логическим (0/1)")


def _param_rows(method, params):
    """Готовит строки секции params для выбранного метода."""
    rows = []
    if method == 'grid':
        if params.get('h') is not None:
            rows.append(('params', 'h', '', params['h']))
        ranges = params.get('ranges')
        if ranges:
            (x1_min, x1_max), (x2_min, x2_max) = ranges
            rows.extend([
                ('params', 'ranges_x1_min', '', x1_min),
                ('params', 'ranges_x1_max', '', x1_max),
                ('params', 'ranges_x2_min', '', x2_min),
                ('params', 'ranges_x2_max', '', x2_max),
            ])
        rows.append(('params', 'compact', '', 1 if params.get('compact', True) else 0))
    elif method == 'hooke':
        x0 = list(params.get('x0') or [0.0, 0.0])
        while len(x0) < 2:
            x0.append(0.0)
        rows.extend([
            ('params', 'x0_1', '', x0[0]),
            ('params', 'x0_2', '', x0[1]),
        ])
        for key in ('h0', 'alpha', 'eps'):
            if params.get(key) is not None:
                rows.append(('params', key, '', params[key]))
    return rows


def session_to_csv(method, coeffs, params=None):
    """Сериализует сессию расчёта в CSV-строку."""
    params = params or {}
    rows = [
        ('meta', 'format', '', SESSION_FORMAT),
        ('meta', 'version', '', SESSION_VERSION),
        ('meta', 'method', '', method),
        ('task', 'c1', '', coeffs.get('c1')),
        ('task', 'c2', '', coeffs.get('c2')),
        ('task', 'objective', '', coeffs.get('objective', 'max')),
    ]

    for index, constraint in enumerate(coeffs.get('constraints') or [], start=1):
        rows.append(('constraint', 'a1', index, constraint.get('a1')))
        rows.append(('constraint', 'a2', index, constraint.get('a2')))
        rows.append(('constraint', 'b', index, constraint.get('b')))
        if constraint.get('name'):
            rows.append(('constraint', 'name', index, constraint['name']))
        if constraint.get('unit'):
            rows.append(('constraint', 'unit', index, constraint['unit']))

    rows.extend(_param_rows(method, params))

    output = io.StringIO()
    writer = csv.writer(output, lineterminator='\n')
    writer.writerow(HEADER)
    writer.writerows(rows)
    return output.getvalue()


def _parse_params(method, raw):
    """Восстанавливает параметры метода из плоского словаря строк."""
    if method == 'grid':
        params = {'h': _number(raw.get('h'), 'h')}
        ranges_keys = ('ranges_x1_min', 'ranges_x1_max',
                       'ranges_x2_min', 'ranges_x2_max')
        if any(key in raw for key in ranges_keys):
            if not all(key in raw for key in ranges_keys):
                raise ValueError("В файле сессии не хватает границ диапазонов перебора")
            params['ranges'] = [
                [_number(raw['ranges_x1_min'], 'ranges_x1_min'),
                 _number(raw['ranges_x1_max'], 'ranges_x1_max')],
                [_number(raw['ranges_x2_min'], 'ranges_x2_min'),
                 _number(raw['ranges_x2_max'], 'ranges_x2_max')],
            ]
        params['compact'] = _flag(raw.get('compact'), 'compact')
        return params

    if method == 'hooke':
        return {
            'x0': [
                _number(raw.get('x0_1'), 'x0_1'),
                _number(raw.get('x0_2'), 'x0_2'),
            ],
            'h0': _number(raw.get('h0', 100), 'h0'),
            'alpha': _number(raw.get('alpha', 0.5), 'alpha'),
            'eps': _number(raw.get('eps', 1e-3), 'eps'),
        }

    return {}


def parse_session_csv(text):
    """Разбирает CSV-файл сессии.

    Возвращает кортеж (method, coeffs, params), готовый для run_method().
    """
    if not isinstance(text, str) or not text.strip():
        raise ValueError("Файл сессии пуст или имеет неверный формат")

    text = text.lstrip('\ufeff')
    reader = csv.DictReader(io.StringIO(text))
    if not reader.fieldnames:
        raise ValueError("Неверный формат файла сессии: нет заголовка таблицы")

    fieldnames = {(name or '').strip().lower() for name in reader.fieldnames}
    if not set(HEADER) <= fieldnames:
        raise ValueError(
            "Неверный формат файла сессии: ожидаются столбцы "
            "section, field, index, value")

    meta = {}
    task = {}
    raw_params = {}
    constraints = {}

    for row in reader:
        row = {(key or '').strip().lower(): value for key, value in row.items()}
        section = (row.get('section') or '').strip().lower()
        field = (row.get('field') or '').strip().lower()
        index = (row.get('index') or '').strip()
        value = row.get('value')

        if not field:
            continue
        if section == 'meta':
            meta[field] = value
        elif section == 'task':
            task[field] = value
        elif section == 'params':
            raw_params[field] = value
        elif section == 'constraint':
            if not index.isdigit() or int(index) <= 0:
                raise ValueError(
                    f"Ограничение «{field}» должно иметь положительный номер в столбце index")
            constraints.setdefault(int(index), {})[field] = value

    version = (meta.get('version') or '').strip()
    if version and version != SESSION_VERSION:
        raise ValueError(f"Неподдерживаемая версия файла сессии: {version}")

    method = (meta.get('method') or '').strip().lower()
    if method not in METHODS:
        raise ValueError(
            "В файле сессии не указан корректный метод расчёта "
            f"(ожидается один из: {', '.join(METHODS)})")

    raw_constraints = []
    for index in sorted(constraints):
        item = constraints[index]
        if not {'a1', 'a2', 'b'} <= set(item):
            raise ValueError(f"Ограничение №{index} в файле сессии задано не полностью")
        raw_constraints.append(item)

    coeffs = parse_coeffs({
        'c1': task.get('c1'),
        'c2': task.get('c2'),
        'objective': task.get('objective'),
        'constraints': raw_constraints,
    })

    return method, coeffs, _parse_params(method, raw_params)
