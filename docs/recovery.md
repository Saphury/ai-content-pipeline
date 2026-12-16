# Backup and recovery

**A3 status** — A clean checkout recovers the source, dependency lock, schema migrations and documentation. Personal data, owner credentials and media stay outside Git. A persistent development volume survives normal restarts but cannot recover a lost volume. A3 verified a separate PostgreSQL export and restore with synthetic data. No lasting copy of the owner's database was created. Scheduled backups and media recovery remain open.

## Repeat the A3 database drill

From the repository root in Codex Cloud, use Python 3.12, uv and the local Docker socket with PostgreSQL 17. The development stack can stay running.

```sh
uv sync --locked --system-certs
uv run --locked python -m scripts.verify_recovery
```

The script generates temporary credentials, starts an isolated container on a random loopback port and creates a synthetic A2 owner. It applies A3 twice, signs in and saves a sample record. It restarts PostgreSQL and starts a fresh Django process. The owner, record and event must still match. The script checks the saved fields together using a SHA-256 digest.

The drill uses `pg_dump -Fc --exclude-table-data=public.django_session` to write a private temporary archive, removes the source container, then restores into another empty container with `pg_restore --no-owner --no-privileges --exit-on-error --single-transaction`. It checks the digest again, verifies old sessions are absent and tests access before and after sign-in. Expect both **Restart passed** and **Restore passed** with a zero exit code. Any failure needs investigation before relying on recovery. The drill closes the archive and stops its disposable containers on normal completion or handled failure. It never mounts the development database volume.

For a real restore use only trusted, encrypted backups and a fresh isolated target with appropriate privileges. Reapply grants for that target. Invalidate any sessions from other backup formats before reconnecting. Bootstrap an owner only on an empty new installation. Never replace an existing owner during recovery.

## A3 rollback

If the A3 application fails, pause writes and preserve the database. The A3 tables are additive. Run the `a2-review` code in a separate checkout with the original private configuration and existing database. Leave both new tables in place to preserve history. Verify owner access and the A2 dashboard before resuming. Avoid reversing the migrations on a database containing records. Test any repair on an isolated copy first.

## Backup schedule

| What | When and where | Verification |
| --- | --- | --- |
| Application and documentation | Commit reviewed changes to private GitHub. Tag milestone checkpoints and preserve dependency locks. | Confirm remote visibility and commit ID. Restore to a fresh checkout and run the documented checks. |
| PostgreSQL | During A5 enable daily automated backups. Verify the hosting plan supports the chosen retention and cost. | Check the most recent successful backup time and investigate missed backups. |
| Independent database export | Proposed weekly and before risky schema changes. Create a PostgreSQL custom format export with a compatible version of pg_dump. Encrypt and store outside the hosting account in owner-controlled storage. | Restore into an isolated database and verify schema, sample records, ownership and audit history. |
| Master references and approved production assets | From B and E respectively, copy originals and essential derivatives to separate owner-controlled storage on addition or change. Keep a dated inventory of storage keys and checksums. | Compare hashes, download and open sample files, and verify private access. |

Prefer existing independent storage. Agree on retention, access, deletion and cost before production. Consider a recoverable trash period for important assets when media management is built. Do not propagate an accidental deletion immediately to every backup. Keep recovery keys in the owner's secure password manager, outside Git and the backup location.

## Restore drill and incident procedure

1. Pause new work and outbound actions. Keep workers, publishing, schedules and webhooks disabled in the restored environment. Record the last known good time and preserve the current state for investigation. A provider may still complete a job or publish an already scheduled post.
2. Restore a compatible reviewed Git revision into a clean environment. Retrieve configuration privately. Restore the database into a new isolated instance, never over the only existing copy. Restore media to separate private storage. Verify the backup timestamp, schema and file inventory before migrations.
3. Check owner permissions, model separation, sample asset hashes, approval records, audit history and protected file access. Test denied access. Report any gaps since the backup.
4. When integrations exist, reconcile pending jobs and every action since the backup against provider history using saved identifiers, times, account mappings and submission references. Compare actual charges and reservations, scheduled posts, cancellations, published links and per-platform outcomes. Reclaim completed outputs where available. Hold ambiguous work for owner review. Never automatically resubmit or republish missing records.
5. Review differences and verify the intended recovery point. After approval, switch over, re-enable work gradually and monitor for duplicate actions. Record elapsed time, lost data, checks and outstanding decisions.

In A4 add media commands and repeat the combined restore with disposable files. Verify live backup settings separately in A5. Repeat the reconciliation drill with simulated providers as jobs and publishing become available.
