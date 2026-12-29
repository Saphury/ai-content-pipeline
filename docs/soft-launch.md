# Operational soft launch — development readiness

Status: not enabled. Use the same private repository, Railway project, PostgreSQL and private R2 bucket for both releases. Preserve A5 rollback until the new release passes verification. No live changes are authorized by this document.

## Audit and dependencies

- Development passed 244 tests and a disposable PostgreSQL 17 restart and restore after the caption migrations. The drill verified historical synthetic media and approval history, not recovery of a populated production caption library. Rehearse on the Railway database major version with isolated data, compare migration history and verify existing records. Back up before changing schema. Prefer a compatible previous build with additive tables retained. Never reverse a data migration blindly.
- Generation and export workers now support private R2 under explicit soft launch controls. Keep publishing and drafts disabled. Production activation is pending.
- The container includes FFmpeg and tzdata. Confirm FFprobe, H.264, AAC and VP9 functionality in the actual image. Long inline requests can approach the web timeout. Measure memory and latency before enablement. Reuse PostgreSQL jobs, avoid relying on the development process or a desktop.
- [Railway rates](https://docs.railway.com/pricing) imply an incremental $3.50/month for two workers averaging a combined 0.25 GB and 0.05 vCPU, or $7 at 0.50 GB and 0.10 vCPU. Examples only. Add existing usage, storage and egress before applying included plan usage. Measure workload and alert below the stop threshold. Seek approval if projected infrastructure exceeds $25. See [Upload-Post scope](milestone-f.md) for the separate publishing budget. No subscription is enabled by this release.
- At review the development ledger had 15 settled Kie entries ($0.852550) and 28 settled Apify entries ($0.384200 including failed runs). No outstanding reservations. These are application records, not invoice verification. Spending settings default to zero. Do not enable tests without explicit approval, scoped limits and available credits.

## Operational acceptance

1. Rotate the exposed database credential under an approved maintenance plan. Verify dependent services, denial of the retired credential, restricted provider secrets, owner login and anonymous denial. Establish independent encrypted backup retention and verify a fresh isolated restore before real assets.
2. With approved synthetic fixtures validate references, media, ordered collections, outputs and derivatives in private R2. Compare bytes and access, signed link expiry, video seeking, mobile playback and revocation. Restart workers during safe read and export operations. Ensure unknown submissions stay paused until reconciled.
3. Verify one owner-approved photo and one short video through generation, review and download, plus a direct carousel in chosen order. Compare cost estimates to settled charges. Confirm edits and retries do not duplicate paid work. Confirm publishing is inaccessible. Release manually only with owner approval.
4. In a later release validate Instagram, TikTok and Facebook per destination through observed outcomes, including draft and manual fallbacks. Require specific live approval. Repeat regression, recovery and cost reconciliation before operational acceptance.

## Accepted F3 and accelerated launch checkpoint

The owner accepted F3 and the offline speech test. A single additional USD 50 authorization covers both development providers combined. Preserve the local VALIDATION_START timestamp (2026-12-21T09:18 UTC, see private environment for exact seconds) across restarts. Never move the baseline or reset the ledger. Daily and monthly global and Kie ceilings of USD 52 accommodate the historical USD 1.236750. The lock checks USD 50 cumulatively across providers, counting unsettled holds even across periods. Disable live flags at close. Never copy these limits to production.

Live synthetic Gemini test on 21 December 2026 returned HTTP 413 for a 25,539,624-byte original. Leave USD 0.01 reserved pending billing evidence. A distinct compressed analysis succeeded at USD 0.000750 and captured all three phrases. USD 49.989250 available. Inputs over 6,000,000 bytes use a versioned H.264 copy, retaining frame dimensions, packet count, orientation, timing and original audio payload. This local threshold is conservative. Visual encoding is lossy. If checks fail use manual prompting. No retry of uncertain submissions.

Development snapshot verified 28 stored objects, including nine generated outputs. Zero export batches. One check-state record lacked an object. Cleanup requires download confirmation. Preserve spend and audit rows. New master files must remain private and outside this sample set.

## Manual release sequence

1. Retain Railway snapshots. Pause writes and workers. Rotate the database role using an interactive PostgreSQL password prompt, synchronize the Railway secret and derived connection variables across all consumers, reconnect and test old credential rejection. Never print a connection URI. Verify manual deploy controls before changes.
2. Follow [recovery](recovery.md) with a matching PostgreSQL client and a private copy of essential R2 objects. Compare object hashes with database records. On a trusted host with GnuPG run `python -m scripts.seal_backup DUMP OBJECT_DIRECTORY OUTPUT.gpg` outside the repository. Use encrypted scratch storage. Save the passphrase separately. Move ciphertext off-provider and test isolated restore before migration.
3. Run `uv run --locked python -m scripts.verify_r2` with restricted temporary credentials for the empty test bucket. Covers privacy, expiry, recovery, representative synthetic media and video ranges. Revoke credentials afterward. Verify application flows separately.
4. After owner release approval deploy the reviewed Docker image with A5 variables. Run `python manage.py migrate --plan` then migrate once on web only. Keep SOFT_LAUNCH off until checks pass. Worker services need the same private database, R2, domain and signing configuration, no public routes, health URL or migration command. Use `python manage.py generation_worker` and `python manage.py export_worker`. Set SOFT_LAUNCH=1 for operations. KIE_GENERATION_ENABLED=1 on web and generation worker, KIE_ANALYSIS_ENABLED=1 on web require private KIE_API_KEY and explicit DAILY_SPEND_USD, MONTHLY_SPEND_USD, KIE_DAILY_USD and KIE_MONTHLY_USD. Defaults block spend. Check cost projection before provisioning.
5. Verify owner and anonymous access, export revocation, queue restart and real downloads. Roll back by pausing workers, disabling outbound flags and reverting to the compatible image. Reconcile every unknown task before resuming.

### Optional production sourcing

Manual uploads remain available without Apify. Set APIFY_ENABLED=1 on the web service only after provisioning a scoped APIFY_API_TOKEN, confirming available credits and setting global caps. APIFY_DAILY_USD and APIFY_MONTHLY_USD inherit their corresponding global limits unless specified. No development file, staged fixture or sample import is used for production live searches. One threaded web process shares the short-lived in-memory preview cache. A restart can expire previews. The durable job and billing records still prevent repeated submission. Revalidate previews, concurrency and memory use before scaling the web service. Production Apify tests remain pending.

## Rehearsal evidence

- Disposable PostgreSQL 17 restart and restore passed. Decrypting the synthetic AES256 backup verified the dump and 12 media files. A second isolated rehearsal on PostgreSQL 18.7 used the actual a5-accepted Git tree to create a synthetic owner, private upload and check record. Restoring a session-free dump into a separate database and migrating to current code retained the owner, both records, media fingerprint and audit event IDs.
- Production settings checked offline with synthetic values. Missing enabled provider credentials fail startup. Django deploy checks flag subdomain HSTS and preload. Keep these off on the Railway domain pending domain review.
- Development M01 and M03 are active. M04 is explicitly retained regardless of display name. Use original named files via the existing profile reference upload workflow. Reject ambiguous assignment. No character test until both the selected model and its reference set are verified.
- No Railway changes or production backup yet. Actual credential rotation, live private storage, worker restart, real provider runs with master references, phone checks and release authorization remain outstanding. Do not clear development samples until the owner confirms download.

- Final regression passed 250 tests including Chromium generation and export through a simulated R2 client with mocked provider responses. Production draft composition returned 404. No live R2 or generation claim follows from this simulation.

### Master reference intake
Development verified six categories each for M01 and M03 by comparing private reads to original PNG bytes. Master reference uploads allow 10 MiB to accommodate the approved originals. Other upload limits are unchanged. 36 targeted media and reference tests passed. Live R2 and generation remain pending.

### Live development validation and recovery checkpoint
- After workspace replacement, the historical development sample archive and original local ledger were unavailable. No cleanup was run. The replacement ledger carries forward the confirmed USD 0.000750 Gemini charge and unresolved USD 0.010000 reservation as two summary rows. These do not reconstruct earlier provider history.
- Tested one Nano Banana Pro image and one five-second Wan 3.0 720P video each for M01 and M03 using the selected face and upper-body originals, a manual bookstore prompt and synthetic guidance source. Both portraits and both silent clips retained distinct appearances on visual inspection. Video checks sampled one frame per second. No automatic quality scoring.
- Four successful provider jobs, four usage events, four development review approvals and four native-frame exports. Verified authenticated downloads by hash and anonymous denial. Each image billed USD 0.09 and each video USD 0.40. Total confirmed under new authorization USD 0.980750, outstanding USD 0.010000, available USD 49.009250. No additional Apify activity.
- Verified local encrypted development dump plus 22 private media objects after decryption. This copy shares the workspace failure domain. Keep originals externally. No independent production backup, release or live R2 acceptance. Owner paused R2 after an incomplete test. Revoke the temporary test token.
- Approved multi-item exports now support downloading all processed copies together in numbered order. Verify all file hashes and current approval before serving. No public storage, permanent archive or provider calls.
- Regression: 251 of 252 passed initially. Updated the browser check to validate the collection ZIP separately from the two individual files. All 19 rerun processing and direct-review tests passed, including the previously failing case. No migration drift.
- 2026-12-22 — Live synthetic R2 validation passed from the development shell using the system CA bundle with TLS verification enabled. Signed read succeeded, unsigned, tampered and expired reads were denied. Recovery restored exact bytes. Reference JPEG and source, generated and export JPEG/MP4 checks passed including video ranges and cleanup. Desktop retry unverified. Revoke the temporary token. Production bucket and deployment remain separate.
- Railway production password regeneration confirmed by Railway. PostgreSQL and the existing A5 web deployment returned online. The replacement deployment became active and /health/ returned HTTP 200 with required tables available. Automatic Git deployment disabled. No direct old-password test. Independent encrypted production backup and restore verification remain pending before migration.
- 2026-12-22 A5 production backup exported encrypted outside Railway. Isolated PostgreSQL 18.7 restore verified 1 owner, 2 file records, 5 audit events and no sessions or login windows. The sole ready PNG matched the restored SHA-256 and length (50,275 bytes). AES-256 GPG archive decrypted and manifest verified. Owner must retain archive and recovery key separately outside Cloud before migration. Refresh if production changes.
- Owner confirmed saving the backup and recovery key. On an isolated PostgreSQL 18.7 restore from the encrypted archive, all 28 migrations applied. Original owner, file and audit fields matched, duration_ms was null on both legacy records, and database readiness passed. Development regression suite passed 262 tests at 698599f. Production release awaits owner approval.

### Approved web rollout at eb37c51

Owner approved production release following the rehearsal. Railway ran the web
pre-deploy migration. The live migration check passed and the one ready R2
object matched its recorded SHA-256. Health and login returned 200. Anonymous
model, image creation, library and export requests redirected to login.
Django reported HSTS subdomain and preload warnings. Keep the existing
host-only HSTS policy on the Railway hostname. SOFT_LAUNCH is enabled.
The export worker passed a single queue check. No paid flags or live publishing
were enabled. Pending checks include owner downloads, revocation, queue
restart and provider configuration. Keep the original development and
validation spending ceiling separate from recurring operating limits.

### Operational interface release candidate

The [operator guide](operations.md) replaces dashboard-based navigation instructions. The app remains owner-only. The web release includes the additive profiles 0008 mapping table. No storage migration or worker changes. Roll back the web revision to eb37c51 if health checks fail, retaining the unused table and original data.

Development verification used isolated PostgreSQL and synthetic files. 263 suite checks passed, followed by 44 focused checks including the new large upload test and Chromium at 1440 and 390 pixels. Tested 20 destinations per width, the drawer, source selection and authorized thumbnail decoding. No live publishing, provider requests or new subscriptions. Physical phone playback, live provider operations and worker liveness remain separate checks.

### Shared reference profiles · v1.12

Run the web release from main using Deploy latest commit with the existing migrate --noinput pre-deploy command. Avoid bookmark edits between migration and web cutover. Atomic profiles 0009 retains the lowest account ID per normalized key and transfers every model relationship. No worker or storage change. Check /health/, application assets, owner access and picker behavior without submitting a search.

If the migration fails, PostgreSQL rolls back the transaction. If it succeeds and a prior web version is required, pause bookmark edits and use the new image to run python manage.py migrate profiles 0008 before restoring b7f38f4. The reverse migration expands shared accounts per model and refuses to discard unassigned bookmarks. If any exist, prefer a forward fix. Never fake migration state.

Development evidence: 271 PostgreSQL regression tests passed and 33 focused checks passed including the migration round trip and isolated Chromium at 1440, 1052 and 390 pixels. Model and platform selection made zero network requests. No paid tests.

### Creator profiles · v1.13

Release the web service from main via Deploy latest commit, with the existing Django pre-deploy migration. Pause edits to reference profiles during cutover. Atomic migration profiles 0010 populates one handle per existing row in place and leaves tag relationships untouched. There were no creation dates in 0009. Existing records retain their ID order. New records sort by timestamp then ID. No worker, media, credential or provider changes.

If a migration fails, check the PostgreSQL transaction result before taking action. After success, prefer a forward fix. Before any new creator data is entered, the new image can run python manage.py migrate profiles 0009 before reverting web to 7bf2a69. Reversal fails safely if names, new timestamps or dual-platform records would be lost. Do not fake or force it.

Offline validation included a PostgreSQL migration round trip with identical usernames on separate platforms, shared tags and duplicate rejection. Chromium checked 1440, 1052 and 390 pixel widths, all four orders, combined filters and Reset, edit persistence, clipboard and both sourcing pickers without provider requests. The old shared submit listener left aria-busy set if the page stayed open. GET forms now skip it. Interrupted POST and progress indicators clear after 12 seconds without resubmitting.

The full PostgreSQL regression suite passed 273 tests.
