# Запасной вариант для Render, если в нативном Python-рантайме не хватает
# системных библиотек для PDF (WeasyPrint).
#
# Как включить:
#   1. В render.yaml заменить `runtime: python` на `runtime: docker`.
#   2. Удалить оттуда строки buildCommand и startCommand (Docker использует CMD).
#   3. Запушить изменения и синхронизировать Blueprint.
#
# Здесь ставятся Pango/Cairo-зависимости и шрифты с кириллицей.

FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

RUN apt-get update && apt-get install -y --no-install-recommends \
        libpango-1.0-0 \
        libpangoft2-1.0-0 \
        libharfbuzz-subset0 \
        libjpeg62-turbo \
        libopenjp2-7 \
        libffi8 \
        shared-mime-info \
        fonts-dejavu-core \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 10000

CMD ["sh", "-c", "flask db upgrade && python -m scripts.seed_db && gunicorn wsgi:app --bind 0.0.0.0:${PORT:-10000} --workers 2 --timeout 120 --access-logfile -"]
