FROM python:3.12-slim AS backend
WORKDIR /app
ENV PYTHONPATH=/app/backend PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 UV_NO_CACHE=1
RUN apt-get update \
    && apt-get upgrade -y --no-install-recommends \
    && rm -rf /var/lib/apt/lists/*
RUN python -m pip install --no-cache-dir uv==0.13.14
COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev --no-install-project --no-python-downloads
COPY alembic.ini ./
COPY backend backend
COPY scripts scripts
COPY data/fixtures data/fixtures
COPY corpus corpus
USER 10001:10001
CMD [".venv/bin/uvicorn", "processiq.api:app", "--host", "0.0.0.0", "--port", "8000"]

FROM node:24-slim AS web-build
WORKDIR /app
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

FROM nginxinc/nginx-unprivileged:stable-alpine AS web
USER root
RUN apk upgrade --no-cache
COPY infra/nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=web-build /app/dist /usr/share/nginx/html
USER 101
