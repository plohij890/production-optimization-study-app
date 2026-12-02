"""Проверяет, что WeasyPrint может собрать PDF в текущем окружении.

Скрипт вызывается из buildCommand на Render. Если системных библиотек Pango
не хватает, сборка не падает: в лог выводится предупреждение, а приложение
запускается без экспорта в PDF (страница вернёт 503).
"""

import sys


def main():
    """Пробует отрисовать минимальный PDF и печатает результат."""
    try:
        from weasyprint import HTML

        pdf = HTML(string='<h1>Проверка PDF</h1><p>Готово</p>').write_pdf()
    except Exception as exc:  # noqa: BLE001 - нужен любой сбой окружения
        print(f'[WARN] PDF недоступен: {exc}')
        print('[WARN] Приложение запустится, но экспорт в PDF будет отдавать 503.')
        print('[WARN] Для PDF на Render используйте Docker (см. README).')
        return 0

    print(f'[OK] PDF работает, размер тестового файла: {len(pdf)} байт.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
