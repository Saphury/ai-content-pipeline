# Milestone D — Content generation

## D1 · Local composition

Owner authorized development following [Milestone C acceptance](milestone-c.md#owner-decision). This step prepares one source-specific draft. It uses no provider credentials, jobs, analysis, purchases or schema changes. Production routes remain disabled. No new infrastructure or deployment.

- Image at /create/image/ targets Nano Banana Pro. Choose a still image.
- Video at /create/video/ targets Wan 3.0. Plan with a still or clip. Actual supported inputs await validation.
- Select an active model and a private, ready Generation source. Import via Source media first. Direct review stays separate. Each carousel slide is selectable and shares usage with its cover. Reuse across models remains available.
- Load the latest ready version of each master view including custom views. All start checked. Adjust for this draft only. No preferences, stars, default prompts, libraries or reusable prompt templates.
- Review a manual prompt and optional instructions separately. Edits invalidate the preview. Draft text is posted to the local app for review and is never saved to the database. Changing inputs discards the draft.

## Acceptance

1. In development save two sample master views on one model. Load an image workspace and verify both appear checked. Uncheck one and review a prompt with an instruction. Confirm only the chosen view appears in the summary.
2. Edit the prompt and review again. Change inputs and verify the old prompt is absent.
3. Repeat with a clip in Video. Check playback, engine name and unchanged usage.

## Later increments

Prefer Kie.ai for both generators and evaluate Gemini through Kie.ai first. Verify actual endpoints, media types, limits, pricing and reliability before enabling calls. Cache completed source analysis by fingerprint, analysis configuration and internal instruction version across models and creative variations. Keep analysis separate from editable source-specific prompts. Persist final prompts, reference versions, provider and spending details per actual job. Require approval and duplicate protection. Only successful qualifying activity records usage once per workflow, including shared carousels. Direct review bypasses analysis.

Consolidate live R2, recovery and provider integration validation before deployment. Keep [C limitations](milestone-c.md#milestone-c-development-acceptance-review), the hosted playback retest and safety backlog open. Manual releases only.

## Development evidence

159 offline PostgreSQL tests passed. Chromium verified image at 1280 pixels and video at 390 pixels, private playback metadata, review, edit invalidation and reset. Automatic and manual master selection tested with disposable fixtures. No new migrations. Owner acceptance pending.
