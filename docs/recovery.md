# Backup and recovery

**A4 status** — A clean checkout recovers the source, dependency lock, schema migrations and documentation. Personal data, owner credentials and media stay outside Git. A persistent development volume survives normal restarts but cannot recover a lost volume. A4 verified a separate PostgreSQL export and a protected copy of an original image using synthetic data. No lasting copy of the owner's database was created. Live R2 object recovery passed separately. Scheduled backups and off-site retention remain open.

## Repeat the A4 database and media drill

From the repository root in Codex Cloud, use Python 3.12, uv and the local Docker socket with PostgreSQL 17. The development stack can stay running.

```sh
uv sync --locked --system-certs
uv run --locked python -m scripts.verify_recovery
```

The script generates temporary credentials, starts an isolated container on a random loopback port and creates a synthetic A2 owner. It applies the full schema twice, signs in and saves the A3 check and an A4 image through the upload endpoint. It restarts PostgreSQL and starts a fresh Django process. The owner, records, original image bytes and creation events must still match. The script checks the saved fields together using a SHA-256 digest.

The drill uses `pg_dump -Fc --exclude-table-data=public.accounts_loginwindow --exclude-table-data=public.django_session` to write a private temporary archive, copies the private media tree into a separate protected temporary directory, removes both sources, then restores into a fresh directory and another empty container with `pg_restore --no-owner --no-privileges --exit-on-error --single-transaction`. It checks the digest again, verifies old sessions are absent, checks anonymous file denial, signs in, compares every byte to the generated original and checks download history. Expect both **Restart passed** and **Restore passed** with a zero exit code. Any failure needs investigation before relying on recovery. The drill closes the archive and stops its disposable containers on normal completion or handled failure. It never mounts the development database volume.

For a real restore use only trusted, encrypted backups and a fresh isolated target with appropriate privileges. Reapply grants for that target. Invalidate any sessions from other backup formats before reconnecting. Bootstrap an owner only on an empty new installation. Never replace an existing owner during recovery.

## Private media recovery

Pause writes for a consistent copy. Pair the PostgreSQL export with the matching private object directory and inventory of IDs, relative keys, byte counts and SHA-256 hashes. A database export alone cannot reconstruct original files. The drill uses separate temporary locations on one computer. It demonstrates restoration only. It provides no protection against loss of that computer.

For a real recovery, use verified, encrypted copies with restricted access. Restore the entire object tree under a fresh private root with its relative keys intact. Never publish the directory or replay provider links. Verify the inventory and compare each original to its recorded hash before opening access. Check a missing or changed object remains unreadable. Investigate differences before deleting or overwriting anything. When R2 is approved, test the same process in an isolated private bucket with separately scoped credentials.

## A4 rollback

Pause writes and preserve both the private directory and database. If necessary, switch to the `a3-review` application using the existing configuration and database. Leave the A4 migrations and object tree intact. A3 displays the check record only. Do not reverse migrations with uploaded data present. Verify owner access and the A3 check, then test the repair against an isolated copy before resuming media writes.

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

Verify live backup settings separately in A5. Repeat the reconciliation drill with simulated providers as jobs and publishing become available.

## A5 recovery evidence and operating procedure

The isolated PostgreSQL 17 drill passed again after freeing temporary build space. A fresh restore matched the synthetic original byte for byte, retained owner and history, denied anonymous retrieval and restored no sessions. A4 separately verified [live test-bucket recovery](r2-validation.md). The production PostgreSQL 18 logical restore checked counts only. Neither drill establishes an off-provider production backup.

Before storing real originals, designate encrypted storage controlled by the owner outside Railway and R2. Pause writes. Export using a private PostgreSQL 18 connection with pg_dump in custom format, excluding data for public.django_session and public.accounts_loginwindow. Encrypt immediately and check the archive inventory. Repeat weekly and before risky changes. Keep decryption keys separately.

At each import and backup, copy ready R2 originals with a scoped reader. Preserve the object key, record ID, byte length and SHA-256 from the same database snapshot in an encrypted manifest. Compare the copied bytes against each digest. Treat absent or mismatched files as failures. Keep the last verified set until a replacement passes.

For a drill, restore to an empty isolated database and a separate private bucket with restricted credentials. Obtain approval before creating resources. Match every object by its exact key and recompute each digest. Validate record ownership, audit links, authenticated download and signed-out denial. Record discrepancies and elapsed time. Keep production untouched until the owner approves a cutover.

## B2 master references

The same isolated drill now includes two versions of M01's face reference. Restore profiles_referenceversion together with profiles_profile, media_assets_filerecord and audit records. Preserve all historical keys in the private inventory. Confirm the version links, identity, original bytes and access restrictions after restart and after restore. See [B2 review](milestone-b.md#b2-review) for compatibility limits.

### Milestone C drill coverage

The disposable drill also checks a reference profile, Instagram draft history and unchanged spending records for a settled search and an unconfirmed submission. It uses synthetic jobs and local media. Reconcile unknown jobs with provider history before restarting production work.

### E processing recovery

The disposable drill approves a synthetic carousel in reverse order and processes it before restart. It compares the original order and decision order independently, binds all three exports to that approval and compares the served lossless derivatives to the respective original checksums. The owner must sign in after restore. Anonymous export requests must still be denied. One simulated historical use and one automatic direct approval must survive with the same event IDs. The export worker is never pointed at owner data.
