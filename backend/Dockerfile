# Imagen de desarrollo de Django, en dos versiones: `app` (el sitio) y `herramientas` (pruebas,
# ruff y uv). La de produccion es Dockerfile.production, en la raiz del repositorio.
FROM python:3.12-slim AS base

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

# El usuario de la app solo puede escribir en /datos, donde vive SQLite.
RUN useradd --create-home --uid 1000 app && install -d -o app -g app -m 0700 /datos

WORKDIR /app

FROM base AS herramientas
COPY --from=ghcr.io/astral-sh/uv:0.13.6 /uv /usr/local/bin/uv
# uv usa este Python y no deja su entorno ni su cache en el repositorio.
ENV UV_PYTHON_DOWNLOADS=never UV_NO_CACHE=1 UV_PROJECT_ENVIRONMENT=/tmp/venv RUFF_NO_CACHE=true
COPY requirements-dev.txt .
RUN python -m pip install -r requirements-dev.txt
USER app

FROM base AS app
COPY requirements.txt .
RUN python -m pip install -r requirements.txt
COPY . .
USER app

EXPOSE 8000

CMD ["sh", "-c", "python manage.py migrate --noinput && exec python manage.py runserver 0.0.0.0:8000"]
