# Multi-stage Dockerfile for robo-market-search API

FROM python:3.12-slim AS builder

WORKDIR /app

# Install build dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    git \
    && rm -rf /var/lib/apt/lists/*

# Copy project files
COPY pyproject.toml README.md MANIFEST.in ./
COPY src ./src

# Install package with all interfaces + Redis support
RUN pip install --no-cache-dir --upgrade pip wheel setuptools \
    && pip install --no-cache-dir ".[all,redis]"

# Final lightweight runner stage
FROM python:3.12-slim AS runner

LABEL org.opencontainers.image.source="https://github.com/AtaCanYmc/robo-market-search" \
      org.opencontainers.image.description="Unified Turkish electronics component search, cart optimization, and REST API" \
      org.opencontainers.image.licenses="Apache-2.0"

WORKDIR /app

RUN useradd --create-home --shell /usr/sbin/nologin appuser \
    && mkdir -p /data \
    && chown -R appuser:appuser /app /data

# Copy installed site-packages and binaries from builder stage
COPY --from=builder /usr/local/lib/python3.12/site-packages /usr/local/lib/python3.12/site-packages
COPY --from=builder /usr/local/bin /usr/local/bin
COPY --from=builder --chown=appuser:appuser /app /app

ENV HOST=0.0.0.0 \
    PORT=8000 \
    LOG_LEVEL=INFO \
    PYTHONUNBUFFERED=1 \
    ROBO_WATCH_DB_PATH=/data/watchlist.db \
    ROBO_HEALTH_DB_PATH=/data/provider_health.db \
    ROBO_WORKSPACE_DB_PATH=/data/workspaces.db

USER appuser

VOLUME ["/data"]
EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=3)" || exit 1

CMD ["robo-api"]
