# Milestone F — Publishing and scheduling

## Upload-Post preparation

[Owner revision v1.10](requirements/AI_Content_Pipeline_Functional_Requirements_Addendum_v1.10.md) selects Upload-Post exclusively. F1–F3 remain offline. No provider key, external upload, subscription or dispatch. Old mappings remain isolated for recovery. Reference profiles remain bookmarks.

Model settings store the [profile username and social account identifiers](https://docs.upload-post.com/api/user-profiles/). Match social_accounts[platform].username exactly and require reauth_required to be false. Missing or ambiguous responses stop planning. Check the Facebook Page explicitly. Use simulated responses only.

The offline planner accepts one draft, matching model mapping, simulated profile, eligible formats, destination and action UUID. Plan ordered multipart [photos and Instagram mixed carousels](https://docs.upload-post.com/api/upload-photo/) or [single videos](https://docs.upload-post.com/api/upload-video/). Keep existing conservative draft limits. Trial Reels require eligibility and manual graduation. Require a TikTok audience. Fall back to manual publishing for unsupported formats or labels, including AI-labeled Facebook photos.

## Live release outstanding

Before enabling transport, verify provider billing and account responses, TikTok creator settings, privacy and disclosure support, platform limits and real-media results. Recheck ownership, approval, verified file bytes, destination and time immediately before dispatch. Persist a unique owner action and immutable payload before submission. Reuse the per-platform idempotency key only for that action. Save returned request and job IDs. Reconcile unknown or partial results via [status](https://docs.upload-post.com/api/upload-status/) before retrying. Verify [schedule changes](https://docs.upload-post.com/api/schedule-posts/) against the owned job. Live operations and scheduled list remain deferred.

## F2 — Local drafts

A finished approved export opens a local Instagram draft. The application derives the model and media order from the current approval, checks all files on save, holds an AI media label on for generated candidates, and asks for a disclosure decision for direct media. The local draft has no destination account or dispatch mechanism. Trial is a format preview only. Proposed times use Eastern local time. Identical submissions resolve to one saved draft. Revocation hides the media link and prevents resubmission.

Passed 20 focused checks with PostgreSQL and isolated Chromium, including direct mixed carousel, image and video draft saves, generated disclosure tampering, repeated submissions, production denial, missing copy, revoked approval and cross-model request fields. No new spending or usage events.

## F3 — Captions

Shared and model-specific captions can be created, edited, archived and inserted into editable local drafts. Drafts retain the resolved text when a caption changes. No live publication. Passed 243 checks on fresh PostgreSQL including Chromium insertion, editing, narrow layout and saved text persistence. Destination scope, version conflicts and duplicate names passed. No migration drift or JavaScript syntax errors.

## Provider replacement evidence

Development migration 0008 applied. All 262 offline tests passed on fresh PostgreSQL. No migration drift. Live account verification, publishing and schedule changes remain untested.
