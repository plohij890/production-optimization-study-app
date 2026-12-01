"""Численные методы оптимизации (паттерн «Стратегия»)."""

from solver.methods.base import OptimizationMethod
from solver.methods.grid import GridMethod
from solver.methods.hooke import HookeJeevesMethod
from solver.methods.registry import MethodRegistry
from solver.methods.simplex import SimplexMethod

__all__ = [
    'OptimizationMethod',
    'GridMethod',
    'HookeJeevesMethod',
    'SimplexMethod',
    'MethodRegistry',
    'default_registry',
]


def default_registry():
    """Создаёт реестр со всеми методами, поддерживаемыми приложением."""
    return MethodRegistry([GridMethod(), HookeJeevesMethod(), SimplexMethod()])
