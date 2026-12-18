# Project guidance for AI Content Pipeline

## Scope and authority

- Read [the requirements](docs/requirements/AI_Content_Pipeline_Functional_Requirements_v1.0.md), [owner clarifications](docs/decisions.md) and the [active plan](docs/milestone-a.md). Treat v1.0 as the agreed business baseline. Preserve it byte for byte. Record proposed changes separately with the affected section, reason, cost or workflow impact and owner decision. Keep approved revisions versioned.
- Work on one milestone at a time. The owner accepted A1 through A3 in Cloud Desktop. A4 including live R2 is formally accepted and the owner revoked the temporary token. A5 is awaiting owner review. Do not start B. Follow [the hosting record](docs/a5.md). Stop before B. Continue private GitHub checkpoints. Guide the owner one action at a time, respect the approved Railway Pro budget and pause for review if projected infrastructure exceeds $25/month. Separate production credentials, database and bucket from all development fixtures. Keep secrets out of chat, logs and Git. Keep the default app local and routine tests offline. Separate opt-in live evidence from simulations. Development sessions last 30 minutes. Production has an eight-hour ceiling and a 30-minute idle timeout. Preserve previous checkpoint tags. Use Cloud Desktop for acceptance tests. The external preview HTTP 400 is a known environment limitation and needs no further troubleshooting at this stage. No separate Windows development environment. Record later approvals and their scope as work proceeds. Report changes, evidence, limitations, costs and the next decision in plain language. Obtain owner validation before moving on.
- The owner requested an early private repository named ai-content-pipeline. Verify its owner and private visibility before uploading. Obtain explicit authorization before other external repository changes, service provisioning, live credential connections, paid calls, deployment or publishing. Use test doubles by default. Never treat a simulated test as a live provider result.

## Engineering rules

- Keep the app standalone. Use PostgreSQL for durable state and private storage keys for files. Check owner authorization on every protected route and object. Separate test and production data. Keep M02 retired permanently and preserve M01 and M03 as specified. Model and reference work starts in B.
- Keep secrets in protected configuration. Commit placeholders only. Exclude local environments, backups, uploads and credentials from source control and build contexts. Redact logs, signed links, errors and screenshots. Avoid accepting user-supplied URLs in A.
- Use authorized media only. Preserve source rights, order, AI provenance, disclosure and originals. Never bypass access restrictions. Enforce human approval and model-to-destination checks before scheduling.
- When first needed, check provider contracts, prices, permissions and limitations against official documentation. Before the first metered integration, implement durable cost records and atomic spend reservations, including concurrent requests. Treat uncertain submissions as unresolved until reconciled. Never blindly retry paid work or posts.
- Keep credentials server-side. Scope integrations to the selected account and environment. Avoid adding future phases, providers, infrastructure or subscriptions speculatively.
- Follow [backup and recovery](docs/recovery.md). Run the combined database and media drill only on disposable data. Verify original bytes, ownership, history and access after restore. Never serve private files from static routes or issue a signed URL to the dashboard. Never include live sessions in an independent export. Reconcile pending jobs and actual publication outcomes after a restore before restarting workers.

## Verification and handoff

- Add reproducible setup, migration, test, deploy and restore commands to README as implementation lands. Document each adapter's supported inputs, failure modes, retry rules and test method.
- Run relevant checks with real PostgreSQL, including a fresh database and restart. Test authorization failures and failed storage writes as well as success. Check for exposed secrets before sharing any work.
- Label every acceptance item passed, failed or untested with the environment and evidence. Keep pending live checks visible. Never claim an unrun test passed.
