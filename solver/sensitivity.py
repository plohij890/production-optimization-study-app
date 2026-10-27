from copy import deepcopy

def apply_equipment_delta(coeffs, delta_percent):
    """Умножает a1, a2 первого ограничения на (1 + delta/100).
    Возвращает новые coeffs (копию)."""
    new = deepcopy(coeffs)
    new['constraints'][0]['a1'] *= (1 + delta_percent / 100.0)
    new['constraints'][0]['a2'] *= (1 + delta_percent / 100.0)
    return new

def apply_income_delta(coeffs, delta_percent):
    """Умножает c1 и c2 на (1 + delta/100)."""
    new = deepcopy(coeffs)
    new['c1'] *= (1 + delta_percent / 100.0)
    new['c2'] *= (1 + delta_percent / 100.0)
    return new

def compute_shadow_price(base_F, new_F, delta_equip_percent, base_hours=24):
    """Теневая цена часа оборудования.
    Прирост F / прирост эффективного времени.
    Если delta_equip отрицательный (ускорение) — эффективное время 
    растёт: base_hours * abs(delta)/100 * (-1)."""
    # Исправлено: ускорение (отрицательный delta) увеличивает доступное время, 
    # а не уменьшает его. 
    # В условии: -10% ускорение (0.02->0.018) эквивалентно увеличению ресурса.
    # time_saved_hours = 24 * (0.02 - 0.018)/0.02 = 24 * 0.1 = 2.4 часа
    time_saved_hours = base_hours * abs(delta_equip_percent) / 100.0
    if time_saved_hours <= 0:
        return 0.0
    return (new_F - base_F) / time_saved_hours

def payback_days(additional_income_per_day, modernization_cost):
    """За сколько дней окупится. Если modernization_cost = 0 или None — 
    вернуть None."""
    if not modernization_cost or additional_income_per_day <= 0:
        return None
    return modernization_cost / additional_income_per_day
