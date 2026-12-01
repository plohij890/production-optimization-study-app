"""Доменный слой: объекты предметной области задачи оптимизации."""

from solver.domain.constraint import (
    DEFAULT_CONSTRAINTS,
    Constraint,
    default_constraints,
)
from solver.domain.model import MathModel
from solver.domain.params import (
    MAX_GRID_POINTS,
    GridParams,
    HookeParams,
    compute_ranges,
)
from solver.domain.result import OptimizationResult
from solver.domain.task import MAX_RESOURCES, OptimizationTask
from solver.domain.validation import (
    OBJECTIVES,
    Objective,
    as_finite_number,
    objective_sign,
    parse_objective,
)

__all__ = [
    'DEFAULT_CONSTRAINTS',
    'Constraint',
    'default_constraints',
    'MathModel',
    'MAX_GRID_POINTS',
    'GridParams',
    'HookeParams',
    'compute_ranges',
    'OptimizationResult',
    'MAX_RESOURCES',
    'OptimizationTask',
    'OBJECTIVES',
    'Objective',
    'as_finite_number',
    'objective_sign',
    'parse_objective',
]
