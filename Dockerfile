FROM python:3.12-slim@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016 AS uv-tool
RUN python -m pip install --no-cache-dir uv==0.13.14

FROM ubuntu:24.04@sha256:168a88cc61bdd95c8f871e3903d4e0a525e340c2b28a70dadd6d1503ecc7c391 AS backend
WORKDIR /app
ENV PYTHONPATH=/app/backend PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 UV_NO_CACHE=1
RUN apt-get update \
    && apt-get upgrade -y --no-install-recommends \
    && apt-get install -y --no-install-recommends python3.12 python3.12-venv ca-certificates \
    && rm -rf /var/lib/apt/lists/*
COPY --from=uv-tool /usr/local/bin/uv /usr/local/bin/uv
COPY pyproject.toml uv.lock ./
RUN uv sync --python /usr/bin/python3.12 --locked --no-dev --no-install-project --no-python-downloads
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

FROM nginx/nginx-unprivileged:1.30.9-alpine3.24@sha256:46616058d7d2fc49ef4c690a474cff668ad5a97e161e1e76b71d66a764c24330 AS web
USER root
RUN apk upgrade --no-cache
COPY infra/nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=web-build /app/dist /usr/share/nginx/html
USER 101
