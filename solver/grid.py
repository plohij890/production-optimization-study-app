import time
from solver.utils import target_function, is_feasible

def solve_grid(coeffs, h, ranges, compact=True):
    """
    Поиск оптимального решения методом сеток.
    ranges: ((min_x1, max_x1), (min_x2, max_x2))
    """
    start_time = time.perf_counter()
    x1_min, x1_max = ranges[0]
    x2_min, x2_max = ranges[1]
    
    best_point = [0.0, 0.0]
    best_value = -float('inf')
    
    all_points = []
    best_history = []
    feasible_count = 0
    total_count = 0
    
    x1 = x1_min
    while x1 <= x1_max:
        x2 = x2_min
        while x2 <= x2_max:
            total_count += 1
            f = target_function(x1, x2, coeffs)
            feasible = is_feasible(x1, x2, coeffs.get('constraints'))
            
            if feasible:
                feasible_count += 1
                if f > best_value:
                    best_value = f
                    best_point = [x1, x2]
                    best_history.append({'i': total_count, 'x1': x1, 'x2': x2, 'F': f})
            
            if not compact or feasible:
                all_points.append({'x1': x1, 'x2': x2, 'F': f, 'feasible': feasible})
                
            x2 += h
        x1 += h
        
    return {
        "best_point": best_point,
        "best_value": best_value,
        "evaluations": total_count,
        "time_ms": (time.perf_counter() - start_time) * 1000,
        "feasible_count": feasible_count,
        "total_count": total_count,
        "trace": {"all_points": all_points, "best_history": best_history}
    }
