import numpy as np

DEFAULT_CONSTRAINTS = [
    {"a1": 0.02, "a2": 0.04, "b": 24},
    {"a1": 0.1,  "a2": 0.4,  "b": 160}
]

def target_function(x1, x2, coeffs):
    """Вычисляет целевую функцию F = c1*x1 + c2*x2."""
    return coeffs.get('c1', 0) * x1 + coeffs.get('c2', 0) * x2

def is_feasible(x1, x2, constraints=None):
    """
    Проверяет ограничения.
    """
    if constraints is None:
        constraints = DEFAULT_CONSTRAINTS
    if x1 < 0 or x2 < 0:
        return False
    for c in constraints:
        if c["a1"] * x1 + c["a2"] * x2 > c["b"] + 1e-9:
            return False
    return True

def parse_coeffs(raw):
    """Валидация входных коэффициентов."""
    if not isinstance(raw, dict) or 'c1' not in raw or 'c2' not in raw:
        raise ValueError("Необходимы коэффициенты c1 и c2")
    
    coeffs = {
        "c1": float(raw['c1']),
        "c2": float(raw['c2']),
        "constraints": raw.get('constraints') if raw.get('constraints') is not None else DEFAULT_CONSTRAINTS
    }
    return coeffs

def compute_ranges(constraints):
    x1_max = 0
    x2_max = 0
    for c in constraints:
        if c["a1"] > 0:
            x1_max = max(x1_max, c["b"] / c["a1"])
        if c["a2"] > 0:
            x2_max = max(x2_max, c["b"] / c["a2"])
    x1_max = int(np.ceil(x1_max / 100.0) * 100) if x1_max > 0 else 100
    x2_max = int(np.ceil(x2_max / 100.0) * 100) if x2_max > 0 else 100
    return {"x1": [0, x1_max], "x2": [0, x2_max]}

def validate_grid_params(params, constraints=None):
    h = float(params.get('h', 0))
    if h <= 0:
        raise ValueError("Шаг h должен быть положительным числом")
    
    if 'ranges' in params:
        ranges = params['ranges']
    else:
        ranges = compute_ranges(constraints if constraints is not None else DEFAULT_CONSTRAINTS)
        
    compact = params.get('compact', True)
    return h, ((float(ranges['x1'][0]), float(ranges['x1'][1])), (float(ranges['x2'][0]), float(ranges['x2'][1]))), bool(compact)

def validate_hooke_params(params):
    x0 = [float(i) for i in params.get('x0', [0, 0])]
    h0 = float(params.get('h0', 100))
    alpha = float(params.get('alpha', 0.5))
    eps = float(params.get('eps', 1e-3))
    if not (0 < alpha < 1):
        raise ValueError("alpha должна быть в диапазоне (0, 1)")
    return x0, h0, alpha, eps
