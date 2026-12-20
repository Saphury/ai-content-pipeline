# Milestone E — Media processing

Development only. The owner accepted [Milestone D](milestone-d.md#accepted). Use the approved Django, PostgreSQL and private storage architecture. No production deployment, paid services or publishing. The owner deferred production decisions until they return. No persistent spending changes. Use local fixtures for routine tests.

## E1 — Media review

Open /review/ to see generated batches and directly routed imports. Filter by origin, model and decision. Job IDs target generated batches. The original generation history remains available. Approving a direct collection completes its handoff, records one shared use for that source and model and preserves all original files. Preview, import, rejection and reset do not count. Reapproval of the same collection does not duplicate usage. Rejection after approval preserves historical usage. Direct approval is a creative decision only.

Migrations 0018 and 0019 add the decision history and expected collection size. Backfill uses the original cover and existing linked slides. It cannot infer a slide already absent before migration. New imports record intended sizes when created. Direct decisions bind the ordered manifest, destination and prior revision for one hour. Incomplete, changed, inactive or unavailable inputs cannot be approved. The server verifies every original before committing usage and approval together. Assemblies with missing files need recovery from the private store.

Passed 213 automated Django tests in development with fresh PostgreSQL. Production and R2 validation remain pending.
