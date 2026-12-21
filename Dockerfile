FROM ghcr.io/astral-sh/uv:0.13.9 AS uv
FROM python:3.12-slim-bookworm
COPY --from=uv /uv /usr/local/bin/uv
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg tzdata && rm -rf /var/lib/apt/lists/*
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PATH="/app/.venv/bin:$PATH" PIPELINE_ENV=production
COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev --no-cache
COPY --chown=10001:10001 . .
USER 10001:10001
CMD ["sh","-c","exec gunicorn config.wsgi:application --bind 0.0.0.0:${PORT:?} --no-control-socket --workers 1 --threads 3 --timeout 180"]
