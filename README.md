# AI Content Pipeline

A private standalone web application for original, disclosed AI creator content. Development takes place in Codex Cloud. The owner needs no separate Windows setup.

**A2 · Owner authentication and protected dashboard** — Ready for [owner acceptance](docs/a2.md). A1 was formally accepted using Cloud Desktop. External and embedded Web Preview returned HTTP 400 during A1 and remain a known development environment limitation. Use Chrome inside Cloud Desktop for A2. Stop before A3.

## Project documents

- [Agreed requirements v1.0](docs/requirements/AI_Content_Pipeline_Functional_Requirements_v1.0.md) and [owner clarifications](docs/decisions.md)
- [Foundation plan](docs/milestone-a.md), [A1 acceptance](docs/a1.md) and [A2 validation record](docs/a2.md)
- [Account setup and cost guide](docs/owner-setup.md) and [recovery plan](docs/recovery.md)
- [Development guidance](AGENTS.md)

## Run in Codex Cloud

For the developer, from the repository root on a Cloud machine with Python 3.12, uv, Docker and Compose v2. Use a private Cloud Desktop terminal. Keep passwords out of command arguments, chat and logs.

```sh
export UV_CACHE_DIR=/tmp/ai-content-pipeline-uv
uv sync --locked --system-certs
python scripts/init_dev.py
docker --host=unix:///var/run/docker.sock compose up -d --wait
uv run --locked --env-file .env python manage.py migrate --noinput
uv run --locked --env-file .env python manage.py check
uv run --locked --env-file .env python manage.py test
uv run --locked --env-file .env python manage.py runserver 127.0.0.1:3000 --noreload
```

Open `http://127.0.0.1:3000/` **inside Cloud Desktop**. The dashboard redirects anonymous visitors to `/login/`. The minimal readiness endpoint `/health/` returns 200 when PostgreSQL responds and 503 on query failure. The development server listens only on loopback and must not be used for production.

## Private setup and recovery

In another interactive Cloud Desktop terminal from the repository root, run this once to set the development owner's password.

```sh
./scripts/setup-owner.sh
```

The wrapper runs `python manage.py create_owner` in the project environment. It creates a single account with username `owner`. Only the owner should enter the password. No default password or public account creation route exists.

For an owner-authorized password reset with trusted terminal and database access, run the following command in the same development environment. Enter the new password twice. Django invalidates previously authenticated sessions when next used. A temporary sign-in limit may still need up to five minutes to clear.

```sh
uv run --locked --env-file .env python manage.py changepassword owner
```

Apply new migrations with `uv run --locked --env-file .env python manage.py migrate --noinput`. Check for unapplied migrations with `uv run --locked --env-file .env python manage.py migrate --check`. Periodically remove expired database sessions with `uv run --locked --env-file .env python manage.py clearsessions`. Active sessions remain intact.

Use Ctrl+C to stop the server. Stop PostgreSQL with `docker --host=unix:///var/run/docker.sock compose stop db`. Run the startup sequence again to resume. Keep the original .env and database volume paired. Changing the password in .env does not update an initialized database.

### Configuration and tests

- `.env.example` lists names only. The initialization script creates a private .env once with random development values for `DJANGO_SECRET_KEY` and `POSTGRES_PASSWORD`. Never reuse them in production. Leave the optional `PREVIEW_HOST` unset for Cloud Desktop.
- PostgreSQL 17 runs on loopback port 55432 with a named development volume. Tests create and dispose of a separate test database. Never use production data here.
- A2 migrations are limited to authentication, session storage and login throttling. A3 covers persistent application records and migration and restore tests. A4 introduces private storage. A5 covers Railway configuration and separately approved live checks.
- Use the lock file for repeatable builds. Keep all secrets, data, exported files and media outside Git. Verify staged changes before any commit or push.

The original requirements file has the following SHA-256 checksum.

```text
f9b9f95c81b7bf4f2463856b333b686079e79716e3f8291df9738aec74e00cb9
```
