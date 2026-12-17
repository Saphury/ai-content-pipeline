FROM ghcr.io/astral-sh/uv:0.13.9 AS uv
FROM python:3.12-slim-bookworm
COPY --from=uv /uv /usr/local/bin/uv
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PATH="/app/.venv/bin:$PATH" PIPELINE_ENV=production
COPY pyproject.toml uv.lock ./
RUN --mount=type=secret,id=build_ca if [ -f /run/secrets/build_ca ]; then export SSL_CERT_FILE=/run/secrets/build_ca; fi && uv sync --locked --no-dev --no-cache
COPY --chown=10001:10001 . .
USER 10001:10001
CMD ["sh","-c","exec gunicorn config.wsgi:application --bind 0.0.0.0:${PORT:?} --no-control-socket --workers 2 --timeout 60"]
