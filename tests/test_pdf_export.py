"""Проверка совместности WeasyPrint и pydyf при формировании PDF.

Регрессия: WeasyPrint 60.1 вызывает ``pydyf.PDF(version, identifier)``
позиционно, а pydyf >= 0.11 сделал эти аргументы именованными, из-за чего
экспорт падал с ``PDF.__init__() takes 1 positional argument but 3 were given``.
"""

import pytest

weasyprint = pytest.importorskip("weasyprint")


def test_weasyprint_builds_minimal_pdf():
    """Минимальный документ превращается в настоящий PDF-файл."""
    try:
        pdf = weasyprint.HTML(string="<p>test</p>").write_pdf()
    except OSError as error:
        pytest.skip(f"WeasyPrint недоступен в системе: {error}")
    assert pdf.startswith(b"%PDF-")
