# syntax=docker/dockerfile:1
#
# Multi-stage build:
#   1. "frontend" (Node LTS) builds the React SPA into static files.
#   2. "runtime" (python:3.12-slim) runs Flask under Gunicorn and serves those
#      files itself, so the whole app is a single origin in one container.

# ---- Stage 1: build the React app -------------------------------------------
FROM node:26-alpine AS frontend
WORKDIR /build

# Install dependencies first so this layer is cached until the lockfile changes.
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci --no-audit --no-fund

COPY frontend/ ./
RUN npm run build

# ---- Stage 2: Python runtime ------------------------------------------------
FROM python:3.12-slim AS runtime

# Commit SHA baked in by CI; reported by GET /api/health for the smoke test.
ARG APP_VERSION=dev

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    FLASK_ENV=production \
    APP_VERSION=${APP_VERSION} \
    PORT=10000 \
    STATIC_DIR=/app/static \
    LOG_DIR=/app/logs \
    DATABASE_URL=sqlite:////app/instance/app.db

WORKDIR /app

# Run as an unprivileged user, never as root.
RUN groupadd --system app && useradd --system --gid app --home-dir /app app

COPY backend/requirements.txt ./
RUN pip install -r requirements.txt

COPY backend/ ./
COPY --from=frontend /build/dist ./static

# Strip Windows line endings in case the repo was checked out with CRLF.
RUN sed -i 's/\r$//' entrypoint.sh \
    && chmod +x entrypoint.sh \
    && mkdir -p instance logs \
    && chown -R app:app instance logs

USER app
EXPOSE 10000

HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
    CMD python -c "import os, urllib.request; urllib.request.urlopen(f'http://127.0.0.1:{os.environ[\"PORT\"]}/api/health', timeout=4)"

ENTRYPOINT ["./entrypoint.sh"]
