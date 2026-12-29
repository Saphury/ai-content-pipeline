# AI Content Pipeline

Current interface and provider scope are documented in the [operations guide](docs/operations.md) and [v1.11](docs/requirements/AI_Content_Pipeline_Functional_Requirements_Addendum_v1.11.md). Earlier milestone notes are historical.

A private standalone web application for original, disclosed AI creator content. Development takes place in Codex Cloud. The owner needs no separate Windows setup.

**[C5f · Stories and Highlights](docs/milestone-c.md#c5f-live-highlights-workspace)** supports offline samples and opt-in development Highlights with C5_TOKEN_FILE and existing spend limits at `/sources/stories/`. Run `uv run --locked --env-file .env python manage.py test tests.test_stories tests.test_live_highlights`.

**[C5e · Individual URL Import](docs/milestone-c.md#c5e-individual-url-import-from-saved-results)** supports opt-in Instagram and TikTok links and saved results in development at `/sources/url/`.

**[C5e · Content Discovery](docs/milestone-c.md#c5e-live-account-review)** offers offline samples and opt-in development account searches at `/sources/discovery/`. Run `uv run --locked --env-file .env python manage.py test` offline. Keep the live token outside Git.

**[C5a–c · Offline Apify planning, selection and sample import](docs/milestone-c.md#c5a-offline-planning)** is available at `/sources/plan/`. No credentials or live runs.
**[C4 · Read-only usage history](docs/milestone-c.md#c4-revised)** follows [v1.5](docs/requirements/AI_Content_Pipeline_Functional_Requirements_Addendum_v1.5.md). Apply media_assets migration 0009.

[Addendum v1.4](docs/requirements/AI_Content_Pipeline_Functional_Requirements_Addendum_v1.4.md) moves media clearance outside the app. Apply migrations through media_assets 0007. Historical declarations remain in the database only. Use a matching backup for rollback because new records have no declaration.

**[C3 · Multiple-file uploads and ordered carousels](docs/milestone-c.md#c3-review)** was accepted in development. Apply media_assets migration 0006 with the setup below. Open `http://127.0.0.1:3000/sources/` in Cloud Desktop.

**[C2 · Manual video import](docs/milestone-c.md#c2-manual-video-import)** was accepted in development. Install FFmpeg and FFprobe (Debian package `ffmpeg`, including libx264 for samples) before running the setup, tests and recovery drill below. Apply migrations through media_assets 0005. Restore the matching code and database together.

**[C1 · Manual source image import](docs/milestone-c.md)** was accepted in development. After local migration, open `http://127.0.0.1:3000/sources/` in Cloud Desktop. Use sample files only.

**Milestone A accepted and closed. [B1 · Model profiles](docs/milestone-b.md) has passed owner acceptance testing. [B2 · Master references](docs/milestone-b.md#b2-review) was accepted in development. [B3 · Model settings](docs/milestone-b.md#b3-review) including extra master references was accepted in development. Milestone B is closed. Choose Master references to add named images and References & accounts to select preferred views.** Sign in at `http://127.0.0.1:3000/models/` inside Cloud Desktop after the setup below. Use fictional test data. Production remains on A5 with manual deployments.

- [Backlog addendum v1.3](docs/requirements/AI_Content_Pipeline_Functional_Requirements_Addendum_v1.3.md) and [Milestones E through G](docs/milestones-e-g.md)
- [Approved addendum v1.2](docs/requirements/AI_Content_Pipeline_Functional_Requirements_Addendum_v1.2.md) and [technical backlog](docs/backlog.md)

## Project documents

- [Agreed requirements v1.0](docs/requirements/AI_Content_Pipeline_Functional_Requirements_v1.0.md) and [owner clarifications](docs/decisions.md)
- [Foundation plan](docs/milestone-a.md), [A1 acceptance](docs/a1.md), [A2 acceptance](docs/a2.md), [A3 acceptance](docs/a3.md) and [A4 validation record](docs/a4.md)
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

Open `http://127.0.0.1:3000/` **inside Cloud Desktop**. The dashboard redirects anonymous visitors to `/login/`. The minimal readiness endpoint `/health/` returns 200 when PostgreSQL can resolve the core application tables and 503 if a table is missing or the query fails. Check pending migrations separately. The development server listens only on loopback and must not be used for production.

## Private setup and recovery

Only for an empty installation, open another interactive Cloud Desktop terminal at the repository root and run this once to set the development owner's password. Skip this step when upgrading or restoring an existing owner.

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
- A4 adds private image storage and file history. Run the [isolated PostgreSQL and media restart and restore drill](docs/recovery.md) from the project root with `uv run --locked python -m scripts.verify_recovery`. Configure migrations and health checks in the Railway web service settings using the [deployment runbook](docs/a5.md).
- Use the lock file for repeatable builds. Keep all secrets, data, exported files and media outside Git. Verify staged changes before any commit or push.

### Private media

The dashboard keeps the A3 sample record separate from A4 images. Use **Use sample image** followed by **Upload privately** to exercise the actual upload form. The development store writes under `private/objects/media/`, outside static serving and excluded from Git. Keep this directory with the corresponding database. Only synthetic or authorized test images belong here.

Run `uv run --locked --env-file .env python manage.py test tests.test_media` for the local and simulated R2 checks. Run `uv run --locked --env-file .env python manage.py cleanup_uploads` to remove abandoned pending objects older than one hour after an interrupted save. Review [storage safeguards and limitations](docs/a4.md) first. No external service, bucket or key is required. GitHub holds the code and database structure. Private data requires separate backups.

The original requirements file has the following SHA-256 checksum.

```text
f9b9f95c81b7bf4f2463856b333b686079e79716e3f8291df9738aec74e00cb9
```

### C5d spending safeguards

Apply migration 0010 with the standard development migration command. Run `uv run --locked --env-file .env python manage.py test tests.test_spending` against disposable PostgreSQL test data. Daily and monthly server settings `DAILY_SPEND_USD` and `MONTHLY_SPEND_USD` default to zero. Leave both unchanged. No live provider is connected. See [spending rules](docs/milestone-c.md#c5d-offline-spending-safeguards).

C5e adds migration 0011 and an internal [development probe](docs/milestone-c.md#c5e-preflight). Keep credentials outside Git. Only an approved development process may invoke start for one selected direct link per Actor. Use check for read-only provider polling and local reconciliation. Never repeat an uncertain submission. The browser planner remains simulated.

C5e development source images allow 24 megapixels, 5 MiB and 6,000 pixels per side. Other image uploads keep the 12 MP limit. See [retest evidence](docs/milestone-c.md#c5e-controlled-retests-and-source-resolution).

For [C5e carousel and date review](docs/milestone-c.md#c5e-carousel-and-date-review), apply development migration 0012 with `uv run --locked --env-file .env python manage.py migrate`. The import limit is 20 files within 25 MiB total. TikTok accepts past end dates. Live Instagram searches end today.

[C5f direct links](docs/milestone-c.md#c5f-direct-collection-links) use /sources/url/. For [creator reference profiles](docs/requirements/AI_Content_Pipeline_Functional_Requirements_Addendum_v1.13.md), run `uv run --locked --env-file .env python manage.py migrate --noinput` in development. Run `uv run --locked --env-file .env python manage.py test tests.test_live_highlights tests.test_saved_accounts` offline.

[C5h Current stories](docs/milestone-c.md#c5h-current-stories) uses the same development settings at /sources/stories/?tab=current. Review is free of new actor runs. Confirming a new search consumes Apify credits.

## D1 development workspaces

With the existing development server running, open /create/image/ or /create/video/. No new configuration. Run `uv run --locked --env-file .env python manage.py test tests.test_generation` for focused checks. See [D1 acceptance](docs/milestone-d.md#acceptance).

[D2 cost review](docs/milestone-d.md#d2-acceptance) uses the same workspaces and focused test command as D1. No provider key or new database migration is required.

D3b development requires `uv run --locked --env-file .env python manage.py migrate` for migration 0013. Run `uv run --locked --env-file .env python manage.py test tests.test_analysis tests.test_generation`. No provider credentials required.

For the development [offline generation queue](docs/milestone-d.md#d4a-durable-offline-queue), run `uv run --locked --env-file .env python manage.py migrate`, review an image or video draft, choose Queue offline check, then run `uv run --locked --env-file .env python manage.py check_generation_queue` once per job. Refresh the creation workspace to see recent checks.

### D4 private development previews

Run `uv run --locked --env-file .env python manage.py migrate` locally. For development databases with successful text-only trials and their original private files, index them once using
```sh
uv run --locked --env-file .env python manage.py shell -c 'from accounts.models import User; from scripts.image_trial import register_trial; owner = User.objects.get(is_owner=True); register_trial(owner); register_trial(owner, video=True)'
```
This reads local files only. Missing or invalid originals require investigation. Never repeat a paid submission to restore a missing file. Run `uv run --locked --env-file .env python manage.py test tests.test_image_trial` for offline checks.

### Development generation worker

Apply migration 0016 with `uv run --locked --env-file .env python manage.py migrate`. Use only the loopback development database and private local files. Generation defaults off. Configure the separate development key, KIE_GENERATION_ENABLED=1 and approved USD limits (DAILY_SPEND_USD, MONTHLY_SPEND_USD, KIE_DAILY_USD, KIE_MONTHLY_USD) in the development environment. Keep production disabled. Run the server and a separate process with the same settings.

```sh
uv run --locked --env-file .env python manage.py generation_worker
```

Use --once for one pass and --job UUID to narrow it to one reviewed batch. Starting the worker will submit queued paid jobs. Stop the worker before restoring data and reconcile unresolved tasks with Kie before restarting. Run offline tests with `uv run --locked --env-file .env python manage.py test`. See [Milestone D](docs/milestone-d.md) for failure and recovery behavior.

### D4j generation history

Apply migration 0017 with `uv run --locked --env-file .env python manage.py migrate`. Open Generation history from the development dashboard or either creation workspace. Review job opens one batch. Approve, Reject and Reset append decisions. A conflicting stale submission returns HTTP 409. Refresh the page to see the latest decision. No worker or provider credentials are required for review. Run `uv run --locked --env-file .env python manage.py test tests.test_candidate_review` for isolated decision tests.

### Milestone D browser acceptance

From the development checkout, point PLAYWRIGHT_PYTHON at an existing Python interpreter with Playwright and CHROMIUM_PATH at Chromium. Run the full suite and optional browser check together.

```sh
PLAYWRIGHT_PYTHON="$(command -v python3)" CHROMIUM_PATH=/usr/bin/chromium \
  uv run --locked --env-file .env python manage.py test . scripts.accept_generation
```

The browser test uses disposable PostgreSQL test data, temporary private storage, a loopback Django server and mocked Kie generation and downloads. It exercises prompt suggestion and editing, mandatory re-review, generation, worker restarts, playback, decision changes and filtering. It never needs live credentials. The regular Django suite does not require Playwright.

### E1 media review

In development run `uv run --locked --env-file .env python manage.py migrate` and open /review/. See [Milestone E](docs/milestone-e.md). Test with `uv run --locked --env-file .env python manage.py test tests.test_direct_review tests.test_candidate_review`.

### Milestone E approved library and private processing

Use a development database and local media only. Apply migrations through 0021. Run `uv run --locked --env-file .env python manage.py export_worker` alongside the development web process, or add `--once` to consume a single queued export. No provider key, extra service or upload is required. Approved items appear in /library/. Choose Preview and export, review the framing, submit and download the finished copies. Decisions and originals remain separate. See [processing checks](docs/milestone-e.md).

Run all regular tests and the two isolated browser scenarios using Chromium and the existing Playwright interpreter.

```sh
PLAYWRIGHT_PYTHON="$(command -v python3)" CHROMIUM_PATH=/usr/bin/chromium \
  uv run --locked --env-file .env python manage.py test . scripts.accept_generation scripts.accept_processing
```

### F development drafts

Run `uv run --locked --env-file .env python manage.py migrate` in development. From a ready private export choose Prepare local draft. Review saved drafts at /drafts/. No additional key or worker is required. [Publishing checks and limitations](docs/milestone-f.md).

See [soft launch](docs/soft-launch.md) for worker activation, spending, backup and release steps. The disposable recovery drill requires GnuPG.

### Upload-Post preparation

With the development environment loaded, run `python manage.py migrate` before starting this revision. Run `python manage.py test tests.test_preferences tests.test_preflight tests.test_direct_review tests.test_captions` against disposable PostgreSQL. Model settings save unverified mappings only. No API key is needed. See [offline inputs and live release gates](docs/milestone-f.md).
