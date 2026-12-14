FROM python:3.12-slim-bookworm

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app

RUN apt-get update \
    && apt-get install -y --no-install-recommends build-essential default-libmysqlclient-dev pkg-config \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt requirements-deploy.txt ./
RUN pip install --no-cache-dir -r requirements-deploy.txt

COPY config config/
COPY manage.py ./
COPY static static/
COPY templates templates/
COPY workshop workshop/
RUN groupadd --gid 10001 xuongnet \
    && useradd --uid 10001 --gid 10001 --no-create-home xuongnet \
    && XUONG_SECRET_KEY=collectstatic-build-only python manage.py collectstatic --noinput

USER xuongnet
ENV DJANGO_SETTINGS_MODULE=config.tunnel_settings
CMD ["gunicorn", "config.wsgi:application", "--bind", "127.0.0.1:8010", "--workers", "2", "--threads", "2", "--timeout", "60"]
