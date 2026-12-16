# AI Content Pipeline

A private standalone web application for original, disclosed AI creator content. Development takes place in Codex Cloud. The owner needs no separate Windows setup.

**A1 · Foundation** — The [private A1 checkpoint](https://github.com/Saphury/ai-content-pipeline/tree/a1-review) passed a clean restore from GitHub. The development system check is ready for owner confirmation. It displays the real status of Django and PostgreSQL. Select **Check again** to repeat the check. There are no user accounts, content records, uploads or live integrations at this step. A2 awaits owner review.

## Project documents

- [Agreed requirements v1.0](docs/requirements/AI_Content_Pipeline_Functional_Requirements_v1.0.md) and [owner clarifications](docs/decisions.md)
- [Foundation plan](docs/milestone-a.md) and [A1 validation record](docs/a1.md)
- [Account setup and cost guide](docs/owner-setup.md) and [recovery plan](docs/recovery.md)
- [Development guidance](AGENTS.md)

## Run in Codex Cloud

For the developer, from the repository root on a Cloud machine with Python 3.12, uv, Docker and Compose v2. The owner can review the authenticated preview without running commands.

```sh
export UV_CACHE_DIR=/tmp/ai-content-pipeline-uv
uv sync --locked --system-certs
python scripts/init_dev.py
docker --host=unix:///var/run/docker.sock compose up -d --wait
uv run --locked --env-file .env python manage.py check
uv run --locked --env-file .env python manage.py test
uv run --locked --env-file .env python manage.py runserver 127.0.0.1:3000 --noreload
```

For an authenticated Codex HTTP preview, set `PREVIEW_HOST` to the exact hostname from the environment's port 3000 preview URL, without scheme or path. Replace the last command with the following command.

```sh
uv run --locked --env-file .env python manage.py runserver 0.0.0.0:3000 --noreload
```

Visit `/` for the development check. The read-only `/health/` endpoint returns HTTP 200 on a successful PostgreSQL query and 503 if the database cannot respond. Confirm with `curl -i http://127.0.0.1:3000/health/`. This development server is unsuitable for public deployment.

Use Ctrl+C to stop the server. Stop PostgreSQL with `docker --host=unix:///var/run/docker.sock compose stop db`. Run the startup sequence again to resume. Keep the original .env and database volume paired. Changing the password in .env does not update an initialized database.

### Configuration and tests

- `.env.example` lists names only. The initialization script creates a private .env once with random development values for `DJANGO_SECRET_KEY` and `POSTGRES_PASSWORD`. Never reuse them in production. The optional `PREVIEW_HOST` allows one exact Codex hostname.
- PostgreSQL 17 runs on loopback port 55432 with a named development volume. Tests create and dispose of a separate test database. Never use production data here.
- No business tables or migrations exist yet. Define the owner user model before initial authentication migrations in A2. A3 covers persistent application records and migration and restore tests. A4 introduces private storage. A5 covers Railway configuration and separately approved live checks.
- Use the lock file for repeatable builds. Keep all secrets, data, exported files and media outside Git. Verify staged changes before any commit or push.

The original requirements file has the following SHA-256 checksum.

```text
f9b9f95c81b7bf4f2463856b333b686079e79716e3f8291df9738aec74e00cb9
```
