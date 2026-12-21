# Milestone F — Publishing and scheduling

## Development boundary

Use simulated accounts and approved synthetic media for offline checks. No Zernio keys, live account connections, external uploads, scheduling, posting or production changes. Existing model links remain drafts. Reference profiles are bookmarks only. Keep formal owner acceptance separate from automated evidence.

## Provider review

- The [official index](https://docs.zernio.com/llms.txt) recommends API v2 for new work. Use the version-specific schemas. Some general guides still describe v1.
- [Social pricing](https://docs.zernio.com/pricing/social) lists two free connected accounts. Verify the actual workspace, billing and account count before connecting. No plan changes.
- [List accounts](https://docs.zernio.com/v2/accounts/list-accounts) uses cursor pagination. Match both profile ID and account ID, Instagram, enabled, active, connected, unrestricted, unparked and no reconnection needed. Keep provider credentials and full account responses out of forms, logs and stored drafts. Trial eligibility requires separate verification.
- [Start upload](https://docs.zernio.com/v2/media/create-media-upload) and [confirm upload](https://docs.zernio.com/v2/media/complete-media-upload) return a public media URL. Upload only after explicit authorization. The [general guide](https://docs.zernio.com/guides/media-uploads) describes seven-day temporary retention with shorter exceptions. Recheck v2 and the workspace policy before relying on it.
- [Create post](https://docs.zernio.com/v2/posts/create-post) requires an idempotency key. A past time may publish immediately. Use explicit future instants with UTC offsets, recheck immediately before dispatch and never use publishNow for scheduled work. Reconcile unknown results before any retry. A success can contain warnings. Check all destinations independently.
- Instagram uses platformOptions with contentType story for Stories. Media decides ordinary Reel, feed photo and carousel. Trial requires trialParams and eligibility. Use manual graduation only in simulations. isAiGenerated covers generated media, independently of caption authorship. Preserve human disclosure review.

## F1 — Offline checks

Passed three development test groups covering Eastern standard and daylight time, nonexistent and repeated clock times, stale schedules, mismatched IDs, missing account fields, disabled destinations, eligibility and disclosure. The local format checks use the [Instagram guide](https://docs.zernio.com/platforms/instagram) as provisional limits, including 20 carousel items, a conservative 8 MB per image and 90 seconds per carousel video. Verify the actual v2 account capabilities and limits before live integration. No transport, credentials or live calls.

## F2 — Local drafts

A finished approved export opens a local Instagram draft. The application derives the model and media order from the current approval, checks all files on save, holds an AI media label on for generated candidates, and asks for a disclosure decision for direct media. The local draft has no destination account or dispatch mechanism. Trial is a format preview only. Proposed times use Eastern local time. Identical submissions resolve to one saved draft. Revocation hides the media link and prevents resubmission.

Passed 20 focused checks with PostgreSQL and isolated Chromium, including direct mixed carousel, image and video draft saves, generated disclosure tampering, repeated submissions, production denial, missing copy, revoked approval and cross-model request fields. No new spending or usage events.

## Revised release order

The owner accepted E. F1 and F2 are offline only. No live Zernio client is connected. Under v1.9, finish F3 and prioritize the production and private-download soft launch with publishing off. Then validate Zernio v2 account mappings, supported photos, multi-image posts, short video and Instagram Stories for Instagram, TikTok and Facebook as applicable. Check TikTok creator and disclosure rules, including draft-to-app completion. Offer explicit manual fallback for unsupported destinations. Trial Reels are conditional and do not block launch.

Require final owner confirmation, recheck times at dispatch, keep per-destination IDs and outcomes and reconcile failed, partial and uncertain responses without blind retries. Support exact scheduling, a scheduled list, status sync, cancellation and rescheduling where available. Verify workspace billing before connections. Six connections at the proposed rate would cost $24 monthly beyond two free accounts. Paid connections need approval.

## F3 — Captions

Shared and model-specific captions can be created, edited, archived and inserted into editable local drafts. Drafts retain the resolved text when a caption changes. No live publication. Passed 243 checks on fresh PostgreSQL including Chromium insertion, editing, narrow layout and saved text persistence. Destination scope, version conflicts and duplicate names passed. No migration drift or JavaScript syntax errors.
