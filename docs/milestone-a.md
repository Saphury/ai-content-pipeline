# Milestone A · Foundation

**Plan approved** · [A1](a1.md), [A2](a2.md) and [A3](a3.md) accepted. [A4](a4.md) development approved. [Live R2 validation](r2-validation.md) passed. A4 formally accepted. [A5](a5.md) accepted. Foundation closed. Continue with [B1](milestone-b.md). [Owner clarifications](decisions.md) supplement v1.0.

The first build should answer one question. Can the owner sign in, save a private file and recover the same file after a restart while everyone else stays locked out?

## Recommended design

Use **Python and Django 5.2 LTS** with the latest supported security patch, simple responsive HTML templates and minimal JavaScript. Django provides password handling, sessions, form protection and a way to upgrade the database as the app evolves. One application keeps those rules in one place and avoids a second frontend deployment. [Django lists extended support through April 2028](https://www.djangoproject.com/download/). Recheck versions before locking dependencies.

Use **PostgreSQL** locally and on Railway. Start with a user type that supports future roles, owner sessions, media records and audit events. Give each file a permanent random identifier and record its owner, storage key, type, size, checksum and state. Keep the file itself in **private Cloudflare R2**. Changing a name or restarting the web service must leave the file accessible. Never save temporary download links as permanent records.

Use one small storage interface for saving, reading and removing test objects. A private local folder outside the public web directory stands in for R2 during development. The R2 version uses the S3-compatible Python client. In A, the server checks ownership and streams small files to the owner. This keeps sign-out effective immediately. Revisit short-lived links before larger videos increase hosting traffic.

## Repository roadmap

A1 includes the project configuration, startup script, development database, templates, tests and documentation. A2 adds owner access, authenticated sessions, private account setup and the protected dashboard. A3 adds file metadata, audit events and a database recovery drill. A4 adds local and R2 adapters, authorized upload and retrieval, and combined recovery tests. A5 uses [Railway service settings](a5.md#railway-web-service-settings).

```text
ai-content-pipeline/
  README.md, AGENTS.md
  docs/                     requirements, plan and owner setup
  config/                   Django settings, routes and server entry point
  accounts/                 owner access, sessions and database changes
  media_assets/             file records, access rules and storage adapters
  audit/                    security and file events
  templates/, static/       responsive pages and styles
  tests/                    shared scenarios and harmless fixtures
  manage.py, pyproject.toml, uv.lock
  .env.example, .gitignore, .dockerignore
  compose.yaml, Dockerfile, railway.toml
```

## Build order and decisions

1. **A1 · Codex Cloud scaffold.** Pin dependencies, start development PostgreSQL with a persistent volume, test the service check and establish the private repository as soon as access permits.
2. **A2 · Owner access.** Define the owner model before the first authentication migrations. Create a single owner privately. Disable registration. Add login throttling, session expiry, logout, request forgery protection and secure production cookies. Protect the home page.
3. **A3 · Persistent data.** Test versioned database changes, record persistence, restart and independent export and restore.
4. **A4 · Private storage.** Use a small generated test fixture. Check actual image format, file size and decoded dimensions. Generate the storage key on the server. Mark uploads pending until storage succeeds. Hide incomplete files, record safe errors and clean up abandoned objects. Run the same tests against the local adapter and a simulated R2 client. Production must refuse to start with missing secrets or simulated storage.
   **Review the demonstration.** Show the owner the checks below, including an access denial. Prepare a reproducible Railway configuration and recovery instructions. The owner has requested guided live R2 validation before A4 closure. Review cost before activation. Do not begin hosting.
5. **A5 · Hosting with separate authorization.** Follow the [owner guide](owner-setup.md). Verify the early private GitHub checkpoint. Use an isolated Railway test environment with one web service and private PostgreSQL, plus a dedicated private R2 test bucket. Build the image with static assets, run database migrations once before deployment and start Gunicorn on Railway's assigned port. Require HTTPS, trusted host settings and debug mode off. Keep automatic deployment disabled. Verify an approved revision, capture estimated costs and record whether to keep or remove test services. Review the deferred maximum session length and inactivity timeout before production. Production release is a separate decision.

## Acceptance record

The private GitHub restore and A1 checks passed. The owner accepted A2. A3 migration, restart and isolated PostgreSQL recovery tests passed with synthetic data. The owner accepted A3. A4 passed local storage, simulated R2 and combined recovery checks. The owner passed all A4 development checks. Live R2 passed. A4 accepted. See the [hosted checks and remaining risks](a5.md#owner-review). Keep any unapproved external checks open.

| Check | Evidence required |
| --- | --- |
| Private repository and build | Verify private visibility and scoped access. A clean checkout builds with documented commands and placeholders. |
| Owner access | Sign in successfully. Anonymous, non-owner, expired and signed-out sessions cannot open the dashboard or read a known file. Repeated failed logins are limited. |
| Database | Apply migrations to a fresh PostgreSQL database and rerun without changes. Restart and verify the same owner, file record and audit event. |
| Media | Upload and retrieve matching bytes locally, then in authorized private R2. Direct unsigned access fails. Invalid, oversized and interrupted uploads leave no readable file. |
| Secrets and deployment | Review code history, build inputs, browser responses and logs for secrets. Run Django deployment checks. Verify Railway configuration, price estimate and approval status. Record actual live tests separately. |
| Recovery | Restore a test database and a separate protected copy of the sample into an isolated environment. Verify matching checksums and access controls. Document recovery and rollback before real content. |

The owner reviews the evidence before B. A live production launch is outside this acceptance decision.

## Later dependencies that affect the foundation

- Keep ownership and permission history attached to each asset. In B, use the six existing references per active model. In C, track production entry separately from browsing. Manual import remains available when Apify cannot return a format, historical Story or reliable ranking.
- Start cost tracking and reserve funds before the first metered request, potentially in C. Daily and monthly limits remain undecided. Hosting and prepaid balances need separate accounting.
- Long-running generation needs persistent jobs, restart recovery and prompt capture of expiring outputs. Reconcile uncertain submissions before retrying. A dedicated worker can wait until needed. Confirm actual NBP and Wan endpoints, inputs, prices and content policies first.
- Preserve originals, audio and disclosure during conversion. Verify device playback. Require complete human-approved collections and verified destinations. Check Upload-Post formats, account limits, time zones and scheduling behavior before live use. Cadence remains open.
