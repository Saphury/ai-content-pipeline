# Technical backlog

[Publishing v1.10](milestone-f.md) supersedes the v1.9 provider choice. Keep publishing offline until separate release approval.

## Foundation follow-up

A5 accepted with [open limitations](a5.md#owner-review). Before sensitive or valuable production content, rotate the exposed database credential and verify dependent connections. Establish independent encrypted database and original media retention with a verified restore and manifest per the [recovery procedure](recovery.md). Do not include secrets or private assets in Git.

Check scheduled snapshot completion, isolated volume and production media recovery, session timing and edge header handling. Confirm actual invoices, email delivery and an alert below the hard stop. Monitor Railway and R2 separately and pause if projected overhead exceeds $25. Retain [temporary media limits](decisions.md#temporary-foundation-limits) including manual cleanup until their respective reviews.

## Approved addendum dependencies

Owner revision [v1.2](requirements/AI_Content_Pipeline_Functional_Requirements_Addendum_v1.2.md) replaces earlier prompt library requirements and moves captions to publishing. For export copies, [v1.14](requirements/AI_Content_Pipeline_Functional_Requirements_Addendum_v1.14.md) supersedes provenance, rights and blocking-metadata rules: strip all provenance, rights and descriptive metadata and apply the fixed iPhone 17 Pro Max profile plus SynthID scrub.

- B and C supply stable versioned model references and authorized source files with fingerprints respectively. Keep reusable source analysis separate from character-specific prompts.
- D validates Gemini through Kie.ai first, Nano Banana Pro and Wan 3.0 input constraints, durations, audio, output quality, reliability and cost. No Gemini version chosen. Check analysis cache scope, fingerprints, configuration and internal analysis instruction revisions, charge deduplication, manual edits, human approval, source bypass and both recreation and reference editing. Use both supplementary files for internal instructions. Provide separate image and video workspaces, manual or dynamic prompts and per-job final text.
- E evaluates ExifTool, FFmpeg, FFprobe and Pillow on export copies. Verify privacy removal, original integrity, fidelity, timing, color, orientation, audio sync, audited failures and the v1.14 export profile. No fingerprint randomization.
- Later only: Topaz, frame interpolation, research agents, agent-assisted queues and wider automation. No new purchases authorized.

## Deferred work from [addendum v1.3](requirements/AI_Content_Pipeline_Functional_Requirements_Addendum_v1.3.md)

- **E · Export privacy.** Test descriptive EXIF, IPTC and XMP cleanup separately from signal watermarks, visible marks and platform disclosures. Preserve originals, quality, technical properties and audit links.
- **E · SynthID removal request.** Resolved by [v1.14](requirements/AI_Content_Pipeline_Functional_Requirements_Addendum_v1.14.md): every exported copy receives a light scrub and reports "SynthID scrub applied (unverified)". Downstream verification remains external; metadata cleanup alone never counts as watermark removal.
- **G · UI/UX redesign.** After core functionality, complete the cross-module desktop and mobile redesign before final regression and release. Keep presentation modular during ongoing development. See the [milestone plan](milestones-e-g.md).

[Addendum v1.4](requirements/AI_Content_Pipeline_Functional_Requirements_Addendum_v1.4.md) applies across future workflows. Legal tracking stays external. Retain optional source links only.

D and E must implement [success-only source usage](requirements/AI_Content_Pipeline_Functional_Requirements_Addendum_v1.5.md) with independent duplicate job prevention.

- C5e — Verify [individual Story targeting](requirements/AI_Content_Pipeline_Functional_Requirements_Addendum_v1.6.md) and per-item costs before enabling live Story links. Keep profile searches separate.

## C5 revised delivery order

[Owner clarification v1.7](requirements/AI_Content_Pipeline_Functional_Requirements_Addendum_v1.7.md) governs new work. Preserve C5a–d as tested building blocks.

1. Owner accepted the C5e offline discovery increment at 1f637c4. Keep the existing cost planner for comparison during transition.
2. Owner confirmed saved-result URL import in development. Live Instagram URL retrieval in development review. Owner confirmed live TikTok video and photo carousel imports. Keep manual fallback.
3. Validate account actors and costs with bounded trials. Test both date edges, pinned and mixed feeds, core metrics against originals, recurring price and completeness. Adapt reservations to verified 1,000-item scopes without raising budgets. Cache live results privately, separate refresh from reranking, show real thumbnails, playback, links and usage. Retire redundant account planner controls once parity is verified.
4. Validate Highlight collections first, then individual Story and Highlight links and proportionate Current Stories support. Never silently expand a single-item request.
5. Add per-model Reference profiles as an independent local list under Model Management. Test CRUD, copy/open, isolation, persistence and zero provider traffic.
6. Recheck private playback, duplicate and automatic usage safeguards, recovery and live R2 before production. Retain manual release control.

C5e account review checkpoint. [Bounded trials](milestone-c.md#c5e-live-account-review) passed for recent metadata, billing and representative thumbnails. Before claiming full discovery coverage verify historical and type-specific retrieval, pinned ordering, metric accuracy, selected live imports, preview playback and expired-link handling. Keep earlier end dates offline until verified. Owner review pending.

Owner accepted the recent TikTok grid and original links. [Carousel and historical checks](milestone-c.md#c5e-carousel-and-date-review) cover the Instagram 12-slide selected import, 20-file capacity and a bounded historical TikTok sample. Retain Instagram historical limitations and verify deeper coverage before promising completeness. Review Highlights provider capabilities next.

[Instagram provider decision](decisions.md#instagram-discovery-provider) supersedes the historical alternative investigation. [C5f offline review](milestone-c.md#c5f-highlights-offline-review) is separate from live Highlights validation. Keep live discovery, individual Story and Highlight retrieval pending provider support. Reference profiles remains the next independent local increment.

[C5f dedicated trial](milestone-c.md#c5f-dedicated-highlight-validation) passed list, covers, targeted collection and private photo import checks. Wire these into the development workspace with explicit cost confirmation, settled-event checks and saved result reuse. Validate a video collection separately.

C5f [Highlight video trial](milestone-c.md#c5f-highlight-video-trial) passed. Keep video support in the shared workflow. No separate video workspace required.

[C5f live workspace](milestone-c.md#c5f-live-highlights-workspace) in development review. Validate direct Highlight URL input, keep precise Story scope and manual fallback, and assess Current Stories separately. Retain live R2 before production.

Owner confirmed C5f direct collection links and C5g reference profiles at a0b18ed. [C5h Current stories](milestone-c.md#c5h-current-stories) accepted by owner in development. Automated expiry coverage added. Live expiry remains unverified. Individual Story links retain manual fallback. Live R2 and recovery remain pending before deployment.

[C5i Instagram discovery previews](milestone-c.md#c5i-instagram-discovery-previews) in development review. Check playback against saved results before starting any new paid search.

[Owner revision v1.8](requirements/AI_Content_Pipeline_Functional_Requirements_Addendum_v1.8.md) retires preferred reference selection. Validate Upload-Post account mappings at live integration. Owner confirmed live Instagram video playback. Expand video failed in Cloud Desktop. Defer the [C5i retest](milestone-c.md#c5i-review) to the deployed website without blocking development.

[Milestone C development review](milestone-c.md#milestone-c-development-acceptance-review) ready for owner acceptance. All 155 offline tests and disposable recovery passed. Keep outstanding live checks in the review open.

Milestone C formally accepted. [D1 local composition](milestone-d.md) approved for development. Carry open C checks forward to predeployment validation. No paid generation or analysis.

[D2 configuration and estimates](milestone-d.md#d2-acceptance) ready for development review. Next proposed step is a local source-analysis and editable prompting workflow with cache reuse tests before any paid integration.

D2 estimates confirmed. [D3a offline review](milestone-d.md#d3a-offline-prompt-assistance) underway. Next evaluate Gemini through Kie.ai without spending. Keep owner review short and defer cosmetic refinements.

D3a confirmed. [D3b offline checks](milestone-d.md) passed. Next implement and test metered analysis safeguards offline before requesting a live trial.

[D3c](milestone-d.md#d3c-offline-spending-checks) adds offline duplicate and expenditure checks. Routine validation is automated. Keep live analysis disabled pending verified pricing, bounded trial approval and isolated credentials.

D3d synthetic preflight prepared. Live still analysis and billing verification await owner approval. No model commitment.

D3d live synthetic still passed. Next prepare a synthetic video and audio comprehension test offline. Separate approval required before another paid request.

D3e synthetic video fixture and duplicate protection verified offline. One live trial approved. Evaluate motion, timing, speech and tone separately before choosing a model.

D3e live MP4 passed core checks with a false pause. D3f offline composition started. Validate structured responses and preserve uncertainty before integration.

D3f structured completion and editor reuse with simulated streams. Next validate the JSON contract using synthetic media with separate approval. Keep dispatch disabled in the web workspace.

D3f live JSON replay passed after handling fenced responses. Audio completeness is partial. Next test the full analysis request lifecycle offline, with an explicit owner action and cache reuse before any dispatch.

D3g explicit analysis implemented in development. Live interface submission requires separate authorization. Keep broader media limits, real-world timing and audio checks, and consolidated integration validation open.

D3g live analysis and D4a offline queue passed. D4b request planning uses synthetic slots. Next validate task submission, status, private output retrieval and billing before expanding to actual model references.

D4c text-only image generation passed. D4d next validates a short Wan 3.0 text-only output. Live reference delivery remains separate.

D4d passed. Keep reference delivery and production storage validation open. No paid retries.

D4e private trial previews passed. Next validate reference transfer using synthetic media only with explicit approval.

D4f passed for one synthetic image reference. Next validate Wan reference input with a separately approved synthetic trial. Keep private R2 validation pending.

D4g single-image Wan reference passed. Next connect reviewed candidate plans to the provider lifecycle in development with simulated transport first. Verify reconciliation and duplicate prevention before live workspace submission.

D4h workspace dispatch passed for single synthetic image and video jobs. Carry forward directional motion review, large-output handling, live multiple masters and video inputs, R2 and worker restart/reconciliation validation before production.

D4i passed in development. Keep conservative clip rounding, verify long and large output delivery and interrupted-worker recovery before production. The temporary test limit expired with the process.

D4j generated candidate decisions added. For E, include eligible direct imports in review, retain decision history and preserve original files. Recheck owner access and approvals before any downstream action.

Milestone D development acceptance checks passed. Owner acceptance pending. See [D validation and remaining limitations](milestone-d.md#development-acceptance-review). Start E only after acceptance.

Owner accepted D. E is active. Keep all production deployment decisions deferred until the owner returns. The one-time D4i spending exception expired. No external spending needed for E development.

[E automated review](milestone-e.md#development-review) passed. Carry forward owner acceptance, rejected-media retention policy, device playback and live storage validation. Keep [publishing preparation](milestone-f.md) simulated. No live account or production actions.

## Accelerated operational MVP

[Owner revision v1.9](requirements/AI_Content_Pipeline_Functional_Requirements_Addendum_v1.9.md) governs release priorities over conflicting older notes. E core accepted. Finish captions, verify full-length Gemini speech and motion, then run approved real-reference quality trials. Prepare the existing Railway deployment for private production and downloads first. Keep publishing disabled until a separate three-platform release. Preserve all historic acceptance records.

Before production, rotate the exposed database secret and reject the old one, verify owner sessions and provider scopes, rehearse migrations and rollback, prove independent encrypted database and essential media recovery, validate R2 across the pipeline, test worker restart and uncertain-job reconciliation, verify spending alerts below shutdown and measure worker usage. Regression and owner acceptance precede enablement. See sections 5–6 for all checks.

Section 8 is the post-launch backlog, including the redesign, recurring queues, calendar enhancements, additional models, carousel generation, quality automation, analytics and optional integrations. No implementation of these items now. Separate approval required for paid tests, production changes, subscriptions, connections and live posts.

The [soft-launch readiness review](soft-launch.md) tracks blockers, resource assumptions and owner acceptance.

### Owner-authorized small additions after live validation
Section 8 items may now proceed incrementally without changing publication or release gates. Image and video creation describe the strengths of the currently available engine. No provider change, template or extra API call.
- Account discovery now compares reported views, likes or comments with the same-format sample median. Local heuristic requires 30 reported values and 80% coverage, before local hiding and display limits. This describes only the retrieved sample. Ranking, billing and retrieval are unchanged. 13 discovery tests passed.
- Activity and costs shows owner-only local ledger totals by provider, open holds across dates and delivery counts by model, engine and latest decision. Reporting periods use Eastern calendar dates. Existing enforcement periods are unchanged. Six review tests passed.
- Compare versions groups existing generated candidates by exact source, with an approved-only filter, cost, prompt and reference version history. Viewing never marks usage, schedules or generates. Seven review tests passed.
- Development drafts have a read-only Eastern week view, model filter, undated count and same-model time overlap alerts. No scheduler or external calls. Nineteen direct workflow tests passed including the spring DST boundary, revocation and production denial.
- Per-slide navigation, scoped progress and editable candidate versions are available. Live job lineage uses migration 0022, applied in development only. The origin is bound to review without changing duplicate identity. 259 regression checks passed before lineage, then 37 focused tests and four saved draft checks passed.

## Operational interface

[Approved v1.11](requirements/AI_Content_Pipeline_Functional_Requirements_Addendum_v1.11.md) advances the shared redesign. See [SOPs](operations.md). Source only from Instagram and TikTok. Facebook is publishing-only. Live Upload-Post delivery remains disabled pending separate authorization.

[Approved v1.14](requirements/AI_Content_Pipeline_Functional_Requirements_Addendum_v1.14.md) governs export copies: JPEG stills, H.264/AAC MP4 videos, fixed iPhone 17 Pro Max profile, all AI provenance and descriptive metadata removed, and a SynthID scrub applied (unverified). No new UI or settings; originals stay unchanged.
