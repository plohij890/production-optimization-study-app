"""Реестр доступных численных методов."""

from __future__ import annotations


class MethodRegistry:
    """Хранилище методов оптимизации по их имени."""

    def __init__(self, methods=None):
        self._methods = {}
        for method in methods or ():
            self.register(method)

    def register(self, method):
        """Добавляет метод в реестр и возвращает его."""
        self._methods[method.name] = method
        return method

    def get(self, name):
        """Возвращает метод по имени или сообщает, что такого нет."""
        try:
            return self._methods[name]
        except KeyError:
            raise ValueError(f"Неизвестный метод оптимизации: {name}") from None

    @property
    def names(self):
        """Имена методов в порядке регистрации."""
        return tuple(self._methods)

    def __contains__(self, name):
        return name in self._methods

    def __iter__(self):
        return iter(self._methods.values())

    def __len__(self):
        return len(self._methods)

    def __repr__(self):
        return f'<MethodRegistry {", ".join(self.names)}>'
