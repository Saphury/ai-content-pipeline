# Backup and recovery

**A2 status** — The Git checkpoint can be restored in a clean working directory. It contains source, schema migrations and documentation. Restoring a checkout onto a new empty database requires private owner setup. Never bootstrap a replacement owner over an existing database. A restored database may contain sessions that were later revoked. Invalidate restored sessions before reconnecting the application. A development volume can survive a database restart but cannot replace independent backups. No production data exists. The following operational safeguards are planned and require verification before relying on them.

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

In A3 and A4 add reproducible database and media commands and test these steps with disposable fixtures. Verify live backup settings separately in A5. Repeat the reconciliation drill with simulated providers as jobs and publishing become available.
