#!/bin/sh
# Run in a private Cloud Desktop terminal. No password arguments or files.
set -eu
cd "$(dirname "$0")/.."
export UV_CACHE_DIR="${UV_CACHE_DIR:-/tmp/ai-content-pipeline-uv}"
uv run --locked --env-file .env python manage.py create_owner
printf '\nPress Enter to close this window.\n'
read -r answer
