# AI Content Pipeline — Functional Requirements v1.0

**Date:** December 15, 2026  
**Status:** Business requirements agreed; implementation and provider validation pending  
**Owner:** AI OFM / Thread 01 — Master Knowledge Base & Strategy

## 1. Objective

Build a private, standalone cloud-hosted web application to coordinate the production and distribution of original, disclosed AI creator content. It should reduce repetitive work, support two initial fictional adult characters, and eventually allow authorized VAs to operate the workflow without access to the owner's ChatGPT account, source code, API secrets or billing accounts.

Codex is the development tool, not a runtime dependency. The application should work independently after deployment. Use simple, incremental development rather than building every phase simultaneously.

## 2. Confirmed technology direction

| Component | Selection |
|---|---|
| Development | Codex |
| Source control | Private GitHub repository |
| Hosting | Railway, cloud-first |
| Structured data | PostgreSQL |
| Media storage | Private Cloudflare R2 bucket |
| Source ingestion | Apify preferred; manual import fallback |
| Image generation | Nano Banana Pro (NBP) |
| Video generation | Wan 3.0 primary; Kling 3.0 Motion Control optional, deferred |
| Publishing | Zernio direct API; MCP optional for administration, not required |
| Infrastructure budget | Target $10–25/month initially, excluding generation, ingestion and publishing fees |

Provider-specific models, endpoints, available modes, limits and prices must be verified against current official documentation before implementing each adapter. Kie.ai is an existing NBP candidate; determine the actual NBP and Wan API endpoints/provider accounts before paid integration. WaveSpeed and the previously researched hosted Wan service are candidates, not additional committed subscriptions. No separate manual generation testing is required before development; validate through small controlled jobs inside the application. Do not assume an existing Google AI Pro subscription includes API access or credits.

## 3. Workflow overview

```text
00 Model Profiles
       |
01 Source Media Browser / Manual Import
       |---------------------------|
02 Content Generation       No generation needed
       |---------------------------|
03 Review & Processing
       |
Approved Content Library (R2 + PostgreSQL)
       |
04 Publishing & Scheduling (Zernio API)
       |
05 Analytics [later]
       |
06 Winning Content & Variants [later] --> Phase 02
```

Media storage and the database are shared infrastructure, not a manual intermediate step. The application automatically maintains model ownership, source history, collection membership and status. Google Drive is optional for export/backup, not required in the production chain.

## 4. Functional requirements

### Phase 00 — Model Profiles (MVP)

- Create and edit model profiles with immutable identifiers and active/inactive status.
- Initial profiles: M01 — Bailey Hayes; M03 — Allison Bennett. M02 — Katie Sullivan remains retired; never reuse that identifier.
- Upload and manage the six existing approved reference images per active model (upper body, face close-up, full body, three-quarter, side profile, smile). Do not recreate existing references.
- Store reference versions, model-specific defaults, saved prompts/captions and Zernio profile/account mappings.
- Select which references to send for a job based on supported provider inputs; make selections visible and editable. Do not assume every endpoint accepts all six.
- Keep model assets, history and destination accounts clearly separated.
- Future character creation module (original face creation/refinement, reference set generation and profile handoff) is explicitly deferred.

### Phase 01 — Content Sourcing (MVP)

- Unified media browser for Instagram and TikTok: enter a profile or supported post URL, choose media type, retrieve a bounded set of available results and show previews/metadata.
- Instagram categories: Reels, photos, carousels, Stories and Highlights. TikTok categories: videos and photo-mode posts where supported.
- Prefer Apify's Instagram and TikTok Actors, with a separate Stories/Highlights Actor if needed. Specific Actor selection is pending validation. Respect provider terms, access restrictions and media rights; browsing public content does not confer permission to download or republish. Import only owned, licensed or otherwise authorized material. Do not bypass private access controls, use captured session cookies or build enforcement-evasion tooling.
- Filters: last 7/30/90 days, custom date range, all time (bounded); max results 10/25/50/100/200/500 where supported; default proposed 50. Stories/Highlights use supported availability filters rather than assuming historical Stories are retrievable.
- Sort returned results by most recent, most viewed or most liked when metadata is available. MVP does not require exhaustive profile retrieval or global all-time popularity rankings. If a provider offers native filtering/sorting within the requested cap, use it when appropriate; otherwise sort only the retrieved set and label the scope. Clearly explain incompatible filters and any added retrieval costs.
- Retrieve previews/metadata first where provider permits; import selected authorized files, preserving carousel grouping and order. Provide manual file upload and optional source URL/attribution when automated ingestion is unavailable.
- Single/multi-select; assign destination model; route to generation or directly to review for assets that need no generation and are authorized for reuse. Do not assume a lifestyle image is automatically licensed merely because no person appears in it.
- Retain platform + stable media ID (fallback canonical URL/content hash), original source metadata, permission/provenance, and production history. Merely retrieving a result does not mark it used.
- Show advisory previously-used warnings when an asset has already entered production: model, phase, date and relevant job/status. Permit intentional reuse with explicit acknowledgment. Prevent accidental repeated submissions. No separate saved-for-later browsing feature.
- Apify free plan first; avoid unbounded retrieval, background scraping or automatic account-wide downloads. Display limits and estimated cost before a retrieval when supported. Verify Story/Highlight availability, pricing, download support and provider compliance; manual import remains available.

### Phase 02 — Content Generation (MVP)

- Model selector, reference selector/defaults, source media preview or direct upload, image/video toggle, saved prompt library, editable prompt, quantity 1–4 candidates per source, supported resolution/aspect/duration settings and cost estimate.
- NBP for images; Wan 3.0 for videos. Evaluate Video Edit and Reference-to-Video modes during integration; expose only actual supported endpoints/inputs. Keep Kling 3.0 Motion Control as an optional future provider, not a launch requirement.
- Support one source with 1–4 outputs. Basic batch across multiple sources is desired if straightforward; lower priority than single-job reliability. Shared defaults at top, expandable per-source additional instructions/overrides. Show effective prompt/settings before submission; clearly distinguish append vs replace if both supported.
- Provide saved shared/model-specific prompt templates with create, edit, duplicate and select. Keep the actual resolved prompt and settings attached to each historical job even after a template changes.
- Persistent asynchronous queue: queued, submitted, running, succeeded, failed, canceled (where provider supports cancel). Persist provider IDs; resume polling after restart; use verified webhooks if supported; use bounded retries and avoid duplicate paid submissions on uncertain outcomes.
- Automatically download completed outputs into private R2 before provider URLs expire; record actual or estimated charge, status, elapsed time and failure reason. Failed jobs and creative rejections are distinct. No blind automatic regeneration after a paid failure or rejection.
- Support controlled one-job integration tests using existing references and original/authorized test material. Preview/confirm estimated spend before paid calls. No bulk live jobs until single-job path is validated.

### Phase 03 — Review & Processing (MVP)

- Gallery of generated and eligible directly imported assets; image/video previews; filter by model, job and status.
- Minimal review controls: Winner (approve) / Loser (reject), return to generation if needed. Super Winner deferred/optional. No comprehensive editor.
- Aspect ratio presets: original, 9:16, 4:5, 1:1, 16:9 as supported; simple automatic fit/crop with preview and no manual zoom slider. Preserve original files; store processed derivatives separately. Video trim optional later if clearly needed.
- Consistent phone-compatible export preset (e.g. iPhone 17 Pro Max playback compatibility) using truthful output metadata. No fingerprint randomization, invented camera-origin tags or removal of AI provenance/disclosure metadata. Preserve audio where applicable and verify output compatibility.
- Support grouped carousel assets, image order and individual preview; approve only complete intended collections. Require human approval before scheduling. Approved assets automatically appear in content library and Phase 04.
- Reject handling: no automatic publishing; retain enough job history for spending/QA, allow explicit deletion of unwanted media subject to retention policy.

### Phase 04 — Publishing & Scheduling (MVP)

- Direct Zernio API adapter. Owner authorizes accounts through normal provider flow; do not store social passwords. Keep credentials server-side. Initially target two Instagram accounts within free allowance if available; TikTok/Facebook later as authorized. Account setup is owned by Thread 03 — Account Creation & Marketing.
- Map model IDs to verified Zernio profiles/account IDs. Only offer destinations belonging to selected model. Validate platform and format support before submission.
- Content types: normal Reel, Trial Reel when eligible, Story, carousel, single image, and supported equivalents on other platforms. Check platform capability per account; do not assume all formats are supported everywhere. Distinct platform-specific metadata, captions and disclosure options where required.
- Shared/model-specific caption template library; edit before posting. Keep the resolved caption and settings in history.
- Both recurring queues and manual scheduling. Configure timezone, posting slots by model/account/content type and optional cadence. Allow exact date/time for one-offs. Queue selects next appropriate available slot, with collision checks. Initial actual cadence is not locked; no default high-volume publishing.
- Optional advisory spacing warnings: initial proposed default 2 hours between Reels of the same type; 1 hour between normal and Trial Reels (course-derived preference, configurable; not platform requirement). Do not impose universal spacing on photos or Stories. Warnings allow intentional override.
- Review schedule and destination before confirmation. Drafts and dry-run mode for testing; never schedule or publish unapproved assets. Warn on duplicate asset + destination; explicit override only where appropriate. Keep an internal calendar and synchronize status with Zernio.
- Upload approved files through documented Zernio media endpoint; create post and save returned post IDs. Prior documentation review indicated unused temporary uploads expire after seven days and become persistent when attached to a scheduled post; re-verify retention/limits during implementation. No required Google Drive hop.
- Track draft, scheduling, scheduled, published, failed, canceled and partial cross-platform outcomes; record published links when available. Do not auto-resubmit a potentially successful unknown request. Support safe cancel/reschedule where API allows; surface clear errors and retry controls.
- Trial Reel eligibility/limits, Story stickers, cross-platform differences and actual account permissions must be verified during integration. No attempt to circumvent platform restrictions.

### Phase 05 — Analytics (basic cost ledger in MVP; full dashboard later)

- Record provider, endpoint, model, job, estimated/reserved/actual cost, currency, timestamp, result and reconciliation status from first integration. Include Apify and generation API usage; distinguish fixed subscription/hosting costs from variable API usage and prepaid credits to avoid double counting.
- Configurable app-wide daily/monthly spend ceiling; reserve estimates transactionally before submission including concurrent pending jobs. Block or require admin budget adjustment when insufficient. Reconcile reservations against billed amounts where available; mark unknown/estimated charges honestly. This is an app-level safeguard, not a guarantee against charges outside the app or provider pricing discrepancies. No numeric production cap selected yet.
- Later dashboard: cost per generated/approved/posted asset, approval rate, provider performance, output volume, views, profile visits, clicks, subscribers, revenue, repeat purchase and retention when data is available and authorized. Attribute metrics to asset/post IDs; do not invent unsupported attribution.
- Individual VA spending caps and activity reports are later additions using the same ledger.

### Phase 06 — Winning Content & Variants (deferred)

- Identify performance-proven assets from analytics, distinct from quality-approved generation winners.
- Create genuinely new creative variations of original or authorized successful concepts (e.g. new scene, action, wardrobe, hook) via existing Wan/NBP adapters. Support multiple distinct prompts, retain parent asset and lineage, route outputs through normal generation and approval.
- No separate provider needed by default. No duplicate-detection bypass or automated reposting of near-identical assets. Build only after useful performance data exists.

## 5. Shared data and infrastructure requirements

Suggested entities (implementation details may evolve): users/roles; model profiles; reference versions; sources and source usage events; media assets/derivatives; collections/ordered members; templates/versions; generation jobs/attempts; cost ledger/reservations; connected account mappings; publishing queues/slots; scheduled posts/platform outcomes; audit events; later analytics and creative lineage.

- Use stable IDs and storage object keys rather than absolute local paths or ephemeral provider URLs as permanent references. Private R2 storage with authenticated or short-lived signed access; explicit retention and backup strategy for database and essential media.
- Cloud-first deployment, private GitHub repository, development/test environment distinct from production where practical. Owner-only secure authentication initially; design user/role ownership for later VA accounts. No public access to the dashboard or media bucket.
- Secrets only through protected environment variables or secret management. Never commit secrets, include them in logs/screenshots, or expose them to client-side code. Use least-privilege credentials, input validation, authorized file access, request limits, and secure handling of untrusted media URLs/uploads. No arbitrary URL fetching into internal/private network addresses.
- Persistent jobs and records survive app redeploys/restarts. Log useful errors without secret disclosure. Track actions and manual overrides. Support basic recovery and backup/restore documentation.
- Use a lightweight, responsive web UI with navigation for phases, galleries, clear status indicators and model selection. Avoid premature employee dashboards, complex workflow builders or comprehensive editors.
- Document exact run/deploy steps, environment variables (placeholders only), schema migrations, provider adapter contracts and test procedure. Use README and AGENTS.md to establish development rules.

## 6. Development sequence and acceptance gates

Implement one milestone at a time; report changes, tests, limitations and next steps. Do not deploy paid infrastructure, connect credentials, run paid jobs or publish live content without owner approval. Use mocked provider responses until authorized. Cloud-first does not prohibit local development/testing.

| Milestone | Scope | Acceptance gate |
|---|---|---|
| A — Foundation | Private repo, app scaffold, authentication, PostgreSQL, R2 adapter, Railway deployment configuration | Authenticated app opens; database migration and private media upload/read tested; no secrets exposed; deployment cost/approval documented |
| B — Model Profiles | Phase 00, six reference uploads per model | Both models selectable, references persist, ownership separated, account mappings configurable |
| C — Source Import | Phase 01, manual upload then bounded Apify adapter(s) | Authorized image/video/carousel import works, preview/sort scope clear, previously-used warning persists; Story/Highlight failures handled gracefully |
| D — Generation | Phase 02, NBP and Wan adapters, prompt templates, job/cost records | One small controlled image job and video job succeed end-to-end in app; failures handled; cost controls work; add basic batch if straightforward |
| E — Review | Phase 03, minimal formatting and approval | Winner/Loser, carousel ordering, aspect presets and approved library routing work; originals preserved |
| F — Publishing | Phase 04, direct Zernio adapter, templates, queue/calendar | Mock and then owner-approved test verifies correct account, approved media, schedule and returned status; no duplicate scheduling; optional spacing warnings |
| G — MVP hardening | Integrated workflow, documentation and cost reconciliation | One complete authorized sourcing-to-scheduled-post path; verified state after restart; clear operational instructions; unresolved provider limitations listed |
| H — Later | Full analytics, winning variants, VA access, character creator | Separate requirements and approval after operational evidence |

## 7. MVP exclusions and open integration questions

Deferred: Kling, extensive batch orchestration, Super Winner, advanced video editing, manual zoom, saved-for-later source browsing, exhaustive global ranking, full analytics dashboard, Winning Content & Variants, VA recruitment/access and per-VA budgets, character creation, AI chatting, phone farms, MCP-dependent publishing and separate Google Drive workflow.

Open questions are implementation validation items, not new business decisions: exact NBP/Wan provider endpoints and costs; Apify Actor selection, Stories/Highlights reliability and sorting semantics; Zernio account authorization/format and queue support; actual hosting usage and retention costs; default spend budget and production posting cadence before live use. If documentation contradicts an assumption, explain the difference and propose the simplest compatible solution. Do not silently expand scope.

## 8. First Codex task

Read this document and prepare a short technical implementation plan for Milestone A only. Recommend a simple maintainable web stack, repository layout, database/storage approach and local development plus Railway deployment workflow. Identify required account creation and credential steps, expected charges, security risks and acceptance tests. Do not start paid provisioning or implement the full pipeline in one pass. After owner approval of the plan, scaffold Milestone A, using mock adapters and placeholder environment variables. Maintain this document as the business baseline; record any proposed changes separately for owner approval.
