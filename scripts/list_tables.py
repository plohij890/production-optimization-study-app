"""Печатает список таблиц в локальной базе данных."""

import sqlite3
from pathlib import Path


def list_tables():
    """Выводит имена таблиц из instance/app.db."""
    connection = sqlite3.connect(Path('instance') / 'app.db')
    cursor = connection.execute("SELECT name FROM sqlite_master WHERE type='table'")
    for row in cursor:
        print(row[0])
    connection.close()


if __name__ == '__main__':
    list_tables()
