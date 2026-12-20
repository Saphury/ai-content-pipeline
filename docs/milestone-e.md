# Milestone E — Media processing

Development only. The owner accepted [Milestone D](milestone-d.md#accepted). Use the approved Django, PostgreSQL and private storage architecture. No production deployment, paid services or publishing. The owner deferred production decisions until they return. No persistent spending changes. Use local fixtures for routine tests.

## E1 — Media review

Open /review/ to see generated batches and directly routed imports. Filter by origin, model and decision. Job IDs target generated batches. The original generation history remains available. Approving a direct collection completes its handoff, records one shared use for that source and model and preserves all original files. Preview, import, rejection and reset do not count. Reapproval of the same collection does not duplicate usage. Rejection after approval preserves historical usage. Direct approval is a creative decision only.

Migrations 0018 and 0019 add the decision history and expected collection size. Backfill uses the original cover and existing linked slides. It cannot infer a slide already absent before migration. New imports record intended sizes when created. Direct decisions bind the ordered manifest, destination and prior revision for one hour. Incomplete, changed, inactive or unavailable inputs cannot be approved. The server verifies every original before committing usage and approval together. Assemblies with missing files need recovery from the private store.

Passed 213 automated Django tests in development with fresh PostgreSQL. Production and R2 validation remain pending.

## E2 — Approved library and export preparation

The approved library derives directly from current decisions. A separate private export request binds the owner, decision revision, ordered media identities, checksums and selected framing. Review changes invalidate previous links. The signed preview expires after an hour. Identical requests resolve to one batch. Browser framing uses contain with black padding or centered cover, with original as the default, plus 9:16, 4:5, 1:1 and 16:9. Preview is approximate for odd dimensions.

Migration 0020 adds the queue. Nine focused review and queue tests passed including mixed approval status, edited tickets, invalidated approvals and repeated submission. Derivative production and playback are separate validation steps.

## E3 — Image export and private worker

Original PNG/JPEG exports preserve compressed image data and verify decoded pixel equality. Remove conventional descriptive EXIF (including GPS), common PNG text and JPEG comments while retaining ICC and orientation. Keep signed, unknown, rights-bearing or ambiguous metadata out of automatic processing when identified. Unsupported IPTC/XMP combinations are blocked. Reframing creates a new image and normalizes orientation. Files are bounded by the current 25 MiB private delivery limit. A failed batch cannot be downloaded in part. Revoke decisions to invalidate downloads. Stopped workers may leave unlisted private derivatives. Deterministic object keys and readback verification prevent overwriting different bytes on retry.

Ten focused tests passed. All five existing generated PNGs were byte-identical in native mode and passed a 4:5 crop test. Tests covered orientation, ICC, privacy, blocked metadata, missing originals, complete batch release and revoked approval. No claim of watermark removal. Production, live R2 and external device playback are untested.
