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

159 offline PostgreSQL tests passed. Chromium verified image at 1280 pixels and video at 390 pixels, private playback metadata, review, edit invalidation and reset. Automatic and manual master selection tested with disposable fixtures. No new migrations. Owner reported successful draft review and testing with carousel media. Master reference selection remains covered by automated fixtures.

Local development logins now last up to seven days with browser-close cookies. Existing sessions keep their original expiry. Production remains at eight hours maximum and 30 minutes idle. Chromium verified separate source and master sample controls without saving test uploads. All 159 tests passed after the change.

Next proposed increment is D2 configuration and candidate count review, with provider capabilities checked before exposing settings. No generation submission or publishing in D1.

## D2 · Configuration and estimates

Owner authorized continuing after D1 draft checks. Local review remains temporary. No generation, publishing, provider authentication, budget reservation, usage update or deployment. The source defaults to prompt guidance only. Selecting reference includes it in the planned model inputs alongside checked masters. No automatic analysis occurs.

- [Nano Banana Pro parameters](https://docs.kie.ai/market/google/pro-image-to-image.md) and [image pricing](https://kie.ai/nano-banana-pro). Plan 1K or 2K at 18 credits and 4K at 24 credits per image. Eight images maximum including the source if included. Explicit PNG or JPG and documented ratios.
- [Wan 3.0 parameters](https://docs.kie.ai/market/wan/3-0-video.md) and [standard video pricing](https://kie.ai/wan3.0-video). Fixed 2–30 seconds, audio on or off, documented ratios and up to ten images. 480P, 720P and 1080P cost respectively 8, 16 and 32 credits per second. One optional reference clip of 1–15 seconds. Combined duration at most 30 seconds. Round reference duration up to a whole second for conservative planning. No automatic duration or Prime pricing.
- Use [published list prices](https://kie.ai/pricing) at USD 0.005 per credit. Multiply by 1–4 candidates, treating each as an independent output. Ignore posted prices. This snapshot excludes analysis, retries and account-specific pricing. Recheck rates, input formats, transparency, dimensions, size, reference mode compatibility, billing precision and full media eligibility before enabling any submission. Local review is not a provider eligibility guarantee.

### D2 acceptance

Choose any source and enter a prompt. Review four 4K images for USD 0.48. In Video keep guidance only and review two five-second 720P outputs for USD 0.80. A four-second reference clip included with those settings increases the estimate to USD 1.44. Changing settings invalidates the prior review. No credit purchase is required.

162 offline tests passed on PostgreSQL. Chromium verified default and edited estimates, reset and layout at 1280 pixels for images and 390 pixels for video. Live provider behavior remains untested. Owner review pending.

## D3a Offline prompt assistance

Owner confirmed both D2 estimates. Group each output control with its label. Default to 9:16 in both workspaces. Keep resolution independent. Defer visual redesign and consolidate owner review.

Suggest prompt reads verified private media locally. Pillow samples an image or FFmpeg extracts a bounded first frame. Cache only technical observations for one hour in the local process, scoped by owner, fingerprint, sampling configuration and revision. Prompt assembly applies current controls, reference labels and creative changes separately. Use suggestion explicitly replaces the editable text. Review stays local. No provider, persistent prompts, job creation, spending or usage updates.

This trial cannot identify scenes, actions or audio. It does not exercise Gemini or guarantee that paid calls are deduplicated. Next validate Kie.ai Gemini input and price documentation and design durable analysis reuse with concurrent request protection before any paid trial.

164 PostgreSQL tests passed. Chromium verified both workspaces at 390, 870 and 1280 pixels, label alignment, suggestion adoption, editing and review. Owner spot check can use one existing source in either workspace.

## D3b · Durable local analysis and offline Gemini checks

Owner confirmed D3a. Automate routine UI checks and reserve owner review for creative quality, workflow decisions and spending.

Migration 0013 replaces the one-hour local cache with completed technical observations in PostgreSQL. The ready original uniquely identifies the owner and fingerprint. Recheck owner, source route, ready state and fingerprint before reuse. A configuration revision separates analysis versions. Concurrent local requests lock the original and share one result. Failure rolls back. Model, prompt, instructions and candidate settings stay out of this cache.

Kie.ai marks [3.5 Flash](https://docs.kie.ai/market/gemini/gemini-3-5-flash.md) deprecated. [3.6 Flash](https://docs.kie.ai/market/gemini/gemini-3-6-flash.md) and [3.8 Flash](https://docs.kie.ai/market/gemini/gemini-3-8-flash.md) document inline JPEG input, streaming content, token counts and credits. The [3.8 listing](https://kie.ai/gemini-3-8-flash) advertises USD 0.225 input and USD 1.125 output per million tokens. Verify multimedia billing separately. No model selected. The offline contract module has no network transport. Test fixtures check JPEG assembly, text extraction, completion, incomplete streams and usage. No real media was sent.

166 offline tests passed including failure rollback, concurrent reuse and invalidation. Chromium verified image and video suggestion, editing and review. No paid duplicate prevention claim. Before any live trial require approval, isolated development credentials, committed spend reservation, durable in-flight identity and reconciliation without automatic retries. Never hold a database lock across a remote call. First validate synthetic stills, then separately verify video, audio and duration support.

## D3c offline spending checks

Run `uv run --locked --env-file .env python manage.py test tests.test_analysis` on development PostgreSQL. The fixture service accepts an authorized still and an injected stream. It has no URL, key, network transport or UI binding. The simulated USD 0.01 reservation and USD 0.005 per credit conversion are test assumptions. Neither guarantees a live price ceiling.

The ledger checks global limits and separate Kie daily and monthly allowances under one lock. Kie defaults to zero. Commit the hold before dispatch. Reuse completed observations by original and configuration. Pending or uncertain jobs block duplicate dispatch even after restart. A new creative direction or destination profile does not create a new analysis identity. Incomplete streams keep their hold. Confirm billing manually before resolving uncertainty. An overrun blocks new Kie work pending review. No automatic retries or source usage changes.

Next validate live terms and enforceable bounds before a separately approved single synthetic still trial. Video, audio, production storage and real provider billing remain untested.

Passed in development on fresh PostgreSQL test databases. All 172 offline tests passed, including concurrent dispatch, cache reuse, timeout, incomplete streaming, spending limits, overrun and cache write failure after confirmed billing. Confirmed bills survive failed cache writes and block resubmission. Process restart was not separately exercised in this step.

## D3d synthetic still preflight

Candidate only. The [Kie listing](https://kie.ai/gemini-3-8-flash) quotes USD 0.225 and 1.125 per million input and output tokens respectively. For example 1,000 input and 200 output tokens cost USD 0.00045 at those rates. Actual image tokenization, reasoning charges and rounding remain unverified. The [native schema](https://docs.kie.ai/market/gemini/gemini-3-8-flash.md) documents low thinking and inline JPEG. No per-call dollar cap was evident. A word request and a local reservation cannot enforce an upstream ceiling.

The offline builder accepts no external media. Run tests.test_analysis.TrialPreflight with the D3c command. Live validation pending separate approval and isolated credentials. Scope is one chat request, no tools or retries. Check for a red circle left of a blue square on white, completion, reported credits and agreement with account billing. No production connection or automatic fallback.

Development PostgreSQL suite passed all 174 offline tests, including synthetic request and illustrative price checks.

Owner authorized one synthetic still request from existing Kie.ai credits. The development-only script scripts/gemini_still_trial.py checks remaining credits first, requires at least two credits and records a one-cent reservation under a fixed job ID on local PostgreSQL. It submits once, disallows redirects and compares reported credits with the balance change. Balance changes may include unrelated account activity or delayed settlement. Any unclear submission retains its hold. Never repeat against a replacement database or change the ID to retry. No automatic execution or UI connection. Keep the temporary key outside Git and remove after use. Test with tests.test_analysis.OneStillTrial using mock balances and response.

All 175 development tests passed offline. Live trial pending temporary development key.

### D3d live result

Passed in development. One approved synthetic JPEG request through Kie.ai Gemini 3.8 Flash correctly described the white background, left red circle and smaller blue square on the right. The completed stream reported 0.06 credits, matching the account balance decrease. The local job settled at USD 0.000300 using USD 0.005 per credit. Verified temporary local credential removal. No retry or production change. This single result establishes still input and billing for the fixture only. Video duration, audio comprehension, realistic scene quality and final model choice remain open.

## D3e video and audio trial

Owner approved one six-second synthetic MP4 analysis on existing credits. Use run_video in scripts/gemini_still_trial.py only on the same local ledger as D3d. The separate fixed job reserves USD 0.01 and allows the prior USD 0.000300 in cumulative Kie spend. No redirects, automatic retries, uploaded sources or production credentials. Confirm the balance change independently. A timeout retains the hold and blocks another submission.

Run tests.test_analysis.OneStillTrial with development FFmpeg including flite, libx264 and AAC. Decode the actual inline fixture to verify motion endpoints, the cut at three seconds, speech energy, silence and the 880 Hz tone. Assess the reply independently for a red circle moving right on white, followed by a yellow square moving down on black. Expect “Seven green apples” near the beginning and a beep around 4.2 seconds. The instruction does not disclose these answers. One short clip cannot establish maximum supported duration or accuracy on real footage.

Development PostgreSQL validation passed all 176 offline tests. Live response and actual billing remain pending.

### Reusable development credential

Owner requested reusing the development key across approved trials. This supersedes the one-trial local deletion workflow. Store the key as a plain file named kie with mode 0600 in a private directory named .pipeline-dev with mode 0700 beside the repository, outside Git and Docker build context. The file remains available to this OS user until removed or the workspace is reset. Do not include it in backups or logs. Replace it when rotating and revoke the old key at Kie.ai. Configure production independently.

The local video trial reads the file on demand when invoked without an explicit key. Production, nonlocal database settings, symlinks and broad file permissions are rejected. Saving a credential never starts a job or grants a spending allowance. Each separately approved trial retains its own job identity and spend controls.

Passed 177 offline tests in development, including repeated reads, production rejection and rejection of a broadly readable test file.

### D3e live result

One approved inline six-second MP4 through Kie.ai Gemini 3.8 Flash succeeded in development. The stream reported 0.06 credits and the balance fell by 0.06 credits. Local ledger settled at USD 0.000300. Both motion directions, objects, colors, backgrounds, three-second cut, exact spoken phrase and beep around four seconds were correct. Fine motion accuracy was partial. The model reported a brief center pause despite continuous movement. Treat timing as approximate and keep drafts editable. Maximum duration, realistic clips and other formats remain unverified.

### D3f offline prompt composition

The existing suggestion function accepts separate scene, motion and audio observations. Recreate from scene details, keep reference edits concise and omit audio from muted outputs. Apply destination views and creative changes at composition time without changing cached facts. Structured input is simulated. The live trial returned prose. The development UI still uses local observations. Next connect validated structured observations to the cache and editor with explicit spend approval before live dispatch.

Passed 178 offline tests on development PostgreSQL, including scene reuse, silent video, still output and reference-edit handling.

### D3f structured cache and editor

An internal completion handler accepts a reserved structured-analysis stream for an owner and fingerprint. Configuration includes provider, model, input format, revision and instruction hash. Recheck source eligibility before storing and reading observations. Confirmed usage remains billed even when validation rejects the response. Incomplete streams retain their reservation. Do not automatically retry.

Suggest prompt prefers validated cached observations and falls back to the existing local helper on a cache miss. Scene, motion and sound can be inspected separately. Review warnings stay outside the proposal. Existing text remains until Use suggestion. The workspace cannot dispatch provider requests. Run tests.test_generation.Workspace on development PostgreSQL with simulated streams. The earlier live trials returned prose and do not validate this JSON contract.

Passed all 181 offline tests in development including structured still and clip streams, cross-profile reuse, manual edits, audio switching and duplicate JSON field rejection with confirmed billing.

### D3f live structured checks

Two one-time development trials used the existing synthetic still and six-second clip. The Kie.ai balance decreases matched the reported 0.07 and 0.11 credits respectively. Ledger costs were USD 0.000350 and 0.000550. No retries. Both Gemini replies used a JSON Markdown fence. Initial strict decoding failed. After accepting a single fenced JSON object, local replay of the same replies passed validation and prompt composition including muted video. Extra prose, multiple blocks and duplicate fields remain invalid.

Still shape descriptions, clip motion, cut time and spoken words matched. The structured clip reply wrongly reported silence after speech and missed the beep despite reporting no uncertainty. Treat sound and timing as estimates. This trial exercised live transport and local replay separately. Web dispatch stays disabled. No real media submitted.

All 182 offline tests passed on development PostgreSQL including fenced input through the video editor and malformed block rejection.

## D3g explicit development analysis

Suggest prompt and Review draft never dispatch. A separate owner-only paid button requires opt-in development settings and a 15-minute signed ticket bound to owner, fingerprint and configuration. Check for a completed result before accessing private storage or credentials and again under a row lock. Reserve USD 0.01 under the shared ledger lock before releasing the transaction for one HTTP POST. Never follow redirects or retry. Show settled cost or unresolved hold and suppress repeat submission. Only completion stores analysis. Keep the owner's prompt and source usage unchanged.

Development limits are deliberately conservative. Use a JPEG preview up to 768 pixels on the long edge or an original MP4 including audio up to six seconds and 1 MiB. No master references or draft text leave the workspace. These limits are local trial choices. The provider may bill above the hold. KIE_ANALYSIS_ENABLED defaults off. KIE_DAILY_USD and KIE_MONTHLY_USD default to zero and include prior Kie trials. App-wide limits also apply. Enable only in an isolated development process within an approved trial. The private key loader now lives in media_assets/kie_development.py. Production remains disabled.

Development PostgreSQL passed 186 offline tests. Additional Chromium checks on an isolated test server passed both image and video selection, narrow and wide layout, mocked Gemini submission, insertion, editing and review. No live request made during these tests. Live interface evidence pending.

### D3g live development evidence

Two synthetic requests through the authenticated Django workspace with CSRF checks passed. The image settled at USD 0.000350 and video at USD 0.000700. Changes in account credits of 0.07 and 0.14 matched even after recomposing with new instructions. Both preserved the current prompt. Browser tests used mock replies. Live opt-in was confined to the trial process.

## D4a durable offline queue

Migration 0014 adds reviewed generation jobs. Review remains free and temporary. Queue offline check saves source and reference fingerprints, selected versions, profile, output settings, prompt, instructions and estimate. An expiring signed review prevents edits on submission. Identical snapshots resolve to one job. Development workers claim one offline job per invocation with PostgreSQL skip-locked semantics. Checked means input validation only. No provider dispatch, new media, billing or source use.

Passed 187 tests on PostgreSQL. Applied 0014 locally. Two synthetic drafts survived process exits, each was checked once in a separate process and repeat submissions returned the checked jobs. No production deployment.

## D4b offline provider request plans

Rechecked the [Nano Banana Pro](https://docs.kie.ai/market/google/pro-image-to-image.md) and [Wan 3.0](https://docs.kie.ai/market/wan/3-0-video.md) createTask schemas. The worker now builds one request per candidate with a deterministic candidate ID, reviewed prompt, output settings and ordered master slots. Only reference mode adds source bytes to the planned inputs. All file addresses use the reserved .invalid domain. No signed URLs or private instructions are included. The worker checks current prices against the reviewed total and verifies reference metadata limits. This does not validate provider acceptance, PNG transparency, output delivery or actual billing.

Next validate a single text-only 1K image through createTask and [recordInfo](https://docs.kie.ai/market/common/get-task-detail.md) after approval. Keep video generation and uploading references separately gated.

All 189 offline PostgreSQL tests passed including both provider mappings, stable candidate IDs, master-only input, and video reference duration pricing.

## D4c live image trial

One approved Nano Banana Pro text-only createTask through scripts/image_trial.py. No uploaded media, callbacks, retry or production access. Fixed reservation and task link in development PostgreSQL. Resume only through poll. Uncertain submission stays blocked. Download only from the allowlisted HTTPS delivery host without credentials or redirects. Check PNG decoding and byte-for-byte private local readback. A confirmed bill survives a failed download.

Passed. The requested vertical red origami boat and teal water appeared. Original PNG 768 × 1376, 1,977,783 bytes, slightly taller than exact 9:16. Preserve original dimensions for later export validation. Task charge and account balance delta both 18 credits (USD 0.09). All 192 offline tests passed, including simulated resume, duplicate prevention, timeout and unsafe delivery URL rejection. Actual restart during live generation and R2 delivery remain untested.

## D4d video preflight

The same trial module now supports a distinct fixed Wan task with video=True. The offline test verifies separate billing identity, a two-second 480P audio-enabled request, MP4 validation and readback using a four-second fixture. All four trial tests passed. Actual duration, audio presence and provider delivery host must be checked separately on live output. No live video generation during preflight.

## D4d live video trial — passed in development

One authorized text-only Wan 3.0 generation, no retries. The 16-credit balance decrease matched the $0.08 ledger charge. Verified 1,153,271 bytes by private local readback (mode 0600). FFprobe measured 480 × 854 H.264, 60 frames at 30 fps (2.000 s), AAC 44.1 kHz (2.020 s). FFmpeg measured non-silent audio (-26.7 dB mean). Four sampled frames showed the red paper boat drifting right. Audio fidelity was not evaluated. All 193 PostgreSQL tests passed. Reference inputs, live R2 and production remain untested here.

## D4e private previews — development

Migration 0015 associates a verified original with its owner, spend record, prompt, dimensions, size and digest. The two synthetic trials have no source or generation job. Recent outputs in each creation workspace show the matching format. Production access disabled. Preview verifies the stored bytes and supports MP4 byte ranges. No source usage or provider calls during indexing or playback.

Passed 194 PostgreSQL tests. Chromium decoded the existing PNG at desktop width and started the MP4 at mobile width, with no horizontal overflow. Anonymous, non-owner, mismatched ownership and checksum failures tested. Reference upload, live R2 and submission from the workspace remain pending.

## D4f reference image trial — passed in development

One approved Nano Banana Pro 1K PNG edit using only the digest-checked synthetic D4c boat. [Kie base64 upload](https://docs.kie.ai/file-upload-api/upload-file-base-64.md) documents 24-hour retention. The temporary link was used in image_input and never stored in the app. The 18-credit balance change matched $0.09. No retries. The 768 × 1376 original stayed intact. The separate 1,930,687-byte output turned the boat yellow with visually consistent framing, folds, water and lighting. Verified private readback and owner preview using the local development host. All 195 PostgreSQL tests passed.

Use poll(reference=True) only for a recorded task. Index a recovered file with register_trial(owner, reference=True). Never submit again to recover. This fixed trial does not validate multiple masters, real identities, Wan reference input or production storage.

## D4g — Wan still reference passed in development

One approved 480P, 9:16, audio-enabled Wan 3.0 request used reference_image_urls with the original synthetic red boat PNG. The balance fell 16 credits, matching the $0.08 ledger charge. No retries. Verified 1,070,874 bytes of private local MP4, 480 × 854 H.264 with 60 frames in 2 seconds, AAC 2.02 seconds. Four sampled frames showed rightward drift with consistent lighting and framing. Verified authenticated readback and HTTP 206 seeking. Audio quality, multiple masters, clip inputs and production R2 remain untested by this trial.

Recover an existing task with poll(video=True, reference=True), then register_trial(owner, video=True, reference=True). Never repeat submission to recover a result.

The offline queue checks local private byte counts and SHA-256 against the reviewed master and source reference records before accepting the plan. Guidance-only sources stay out of the provider inputs. Missing or changed inputs block the check. All 197 PostgreSQL tests passed, including a same-size altered master and duplicate submission prevention. Workspace dispatch remains offline.

## D4h — reviewed workspace generation

Development only. A distinct signed 15-minute review binds the selected profile, source, references, prompt, settings and estimate. Generate reserves all candidates atomically. Identical submissions return the saved job. A changed draft needs fresh review. The offline check remains separate. The PostgreSQL worker serializes dispatch, checks file digests and owner, uploads only planned inputs, and sends one createTask per candidate. The task ID is recorded before polling. Uncertain submissions retain their reservation. Reconcile manually and never blindly retry. An interrupted claim without a task ID requires the same treatment.

The worker retrieves completed originals from the approved HTTPS host without credentials or redirects. It retries reads only and pauses long-running polls after two hours. Check the original task and bill before any recovery. Confirmed charges survive storage failures. Missing charges stay reserved. Development delivery is bounded to 25 MiB per file, JPEG/PNG up to 25 MP, and the current MP4 validation limits. Outputs are private. Each batch records one use after its first verified save, shared through the carousel cover. Progress refreshes via local GET while the workspace is visible. No browser is required for worker retrieval.

Passed 201 PostgreSQL tests including insufficient batch budget rollback, signed review, replay, failed and uncertain tasks, partial download recovery and usage idempotency. Live synthetic checks used authenticated Django workspace POSTs and worker passes. Nano Banana Pro delivered a purple boat at 768 × 1376 ($0.09). Wan delivered a 480 × 854 MP4, 60 H.264 frames in two seconds with AAC audio ($0.08). Chromium decoded the still and played the clip. Both duplicate POSTs returned existing jobs. Each successful job recorded exactly one use. The boat drifted right despite a request for leftward movement. Direction fidelity remains a creative review item.

Not validated live here: multi-candidate batches, multiple masters, clip uploads, large files, private R2, production worker and deployment. Production stays disabled.

## D4i — multiple masters, candidates and clip reference

Passed in local development. The application daily limit blocked the initial reservation before submission. The owner approved a process-only $1.30 daily ceiling for this run, with the $2 monthly ceiling unchanged. No persisted limit change. A blocked review now identifies application or Kie.ai and daily or monthly scope. A failed reservation rolls back the entire batch.

* Two synthetic masters (yellow and purple paper boats), guidance-only source, two Nano Banana Pro 1K candidates. Each image contained both boats in a different composition. Two distinct private outputs at $0.09 each, one source use for the batch.
* One 2.020-second MP4 as Wan reference. The resulting blue boat appeared in four sampled frames. H.264 480 × 854, 2.000 s, AAC 2.020 s. The estimate rounded input duration up to three seconds and reserved $0.20. Kie billed $0.16. Keep the conservative estimate until more durations are verified.
* The 68-credit balance decrease matched $0.34 in settled entries. The duplicate signed POST for each job returned the existing job. The synthetic profile was deactivated. A fresh worker skipped completed jobs. A guarded direct recheck invoked no provider API, left one use per job and verified all three private SHA-256 digests.
* 204 PostgreSQL tests passed. Tests cover both budget periods and scopes, shared master uploads, candidate payloads and MP4 reference pricing. Synthetic objects do not establish human identity consistency or exact motion fidelity. Live R2 and mid-flight production recovery remain open.

### Worker interruption checks

206 tests passed after adding two simulated interruption states. After a claim without a task receipt, the batch becomes uncertain, holds both reservations and makes no new provider requests. Reconcile before resuming. After a settled bill and private file write without an output row, the worker reads the original task, verifies identical bytes, and completes exactly one output and usage record. This requires the original result to remain available. No paid recovery tests or production changes.

## D4j — generation history and candidate decisions

Owner-only development history at /create/history/ includes live workspace jobs, including failures, with eight jobs per page. Excludes standalone provider trials and offline checks. Filter by model, job UUID and current candidate decision. Decision filters narrow the displayed candidates while keeping their original positions and the whole job cost. Open prompt and settings for source preview, reference versions and the final prompt. Return to generation opens a fresh draft with the original source and active model.

Approve or reject each candidate independently. No automatic rejection of siblings. Reset restores pending status. Decisions append owner and time to a protected history. The server locks the output and checks the revision, treats repeats as idempotent and refuses conflicting stale decisions. These decisions never enqueue paid work, mark a new use, delete files or authorize publishing. Retain direct imports, processing and export workflows for Milestone E.

Development Chromium verified four existing jobs with five outputs at 1280 and 390 pixels, including private PNG decoding, MP4 playback and pending filtering. Existing candidates were left untouched. Isolated PostgreSQL tests cover independent decisions, stale and duplicate actions, reset, access control, CSRF, hidden trials, failures and prompt escaping.

Full development regression passed with 209 tests. Migration check clean. No provider calls or production deployment.

## Development acceptance review

The owner decision remains pending. The latest approved addenda govern prompting and reference selection. Saved templates, libraries, preferred categories and model default prompts remain removed.

| Area | Evidence |
| --- | --- |
| Composition and estimates | Separate image and video workspaces, automatic reference selection, editable suggestions, manual prompts, source preview and signed review. A browser edit invalidates the previous review. |
| Analysis | Earlier live synthetic Gemini still and clip trials passed. Offline coverage includes cache reuse, concurrent requests and failure behavior. The current prompt is composed from observations and creative instructions. |
| Delivery | Earlier live trials covered both models, multiple masters, clip reference and two candidates. The final read-only check matched byte counts and SHA-256 for all nine private originals. Four workspace jobs produced five outputs and exactly one usage event per job. Four standalone trial outputs were excluded from workspace history. |
| Spend | Development ledger audit found 15 settled Kie entries, USD 0.850000 for generation and USD 0.002550 for analysis. No open Kie reservations. No additional charge for the final review. |
| Human review | Owner decisions retain history independently of provider status. The isolated browser flow uses mock provider replies. Existing development decisions were untouched. |

### Carry forward

Keep production generation disabled until consolidated integration and live R2 validation, worker recovery, deployment review and spending checks. Rotate exposed credentials and establish independent backup retention before sensitive or valuable content. Development analysis still uses local clip limits of six seconds and 1 MiB. Verify large deliveries, longer clips, provider retention, real identity consistency and directional motion. The MVP works on one source per batch. Multi-source batching and provider cancellation remain unverified. No automatic paid retries. Direct-import review, processing and exports belong to E.

Final rerun passed 210 tests on fresh PostgreSQL, including the optional Chromium test at desktop image and narrow video widths. Django system checks, migration drift check and JavaScript syntax passed.

## Accepted

The owner formally accepted Milestone D after the 210-test checkpoint and authorized E. Carry forward the listed limitations. Production decisions remain deferred until the owner returns.

## Operational revision v1.9 — full clip validation

This supersedes the six-second, 1 MiB development gate. The local request builder accepts validated source MP4 files through 20 seconds and 25 MiB (26,214,400 bytes). These are application bounds. The [Kie Gemini 3.8 Flash contract](https://docs.kie.ai/market/gemini/gemini-3-8-flash.md) describes inline base64 and up to ten files. It does not establish a video byte or duration ceiling. Do not substitute another provider's limit. A 25 MiB original becomes roughly 33.3 MiB before JSON overhead. Verify worker memory and timeouts before production.

The full original goes to the endpoint with its existing audio. No temporary transcode, trimming, silent fallback or paid retry. The source duration is independent of the requested generated duration. Video instructions request opening, middle, ending, timed speech, ambient sound and explicit uncertainty. Blank motion or audio fields are rejected. Text alone cannot establish complete comprehension. The revised video configuration has its own cache identity. Still image cache keys stay unchanged. Check the ledger before repeating any prior work. Local first-frame suggestions are not Gemini analysis.

### Live validation plan — approval required

1. First use one synthetic speech fixture. Compare the transcript against “Start at the harbor”, “Cross the bridge” and “Finish at the lighthouse” at about 0, 6 and 12 seconds. Verify red, green and blue boxes moving between locations, underlying animated patterns and uncertainty. Record request bytes, duration, provider response, billed usage and cache reuse. A successful test establishes a lower bound only. Do not resend unknown or failed requests. Obtain separate approval for any additional limit probe. If necessary, evaluate a private temporary copy with complete duration, verified audio, playback, detail and cleanup before any paid fallback.
2. With an approved active profile and owner-selected media, verify reference versions and checksums, two references where supported, editable source-specific prompt and estimated cost. Start with one 1K image and one short Wan clip only after specific approval. Compare face, clothing, framing, temporal consistency, motion direction, speech and audio against intent. Review manually. Check candidate preview, approval, export, private download, unchanged originals and actual expenditure against reservations. No automated scoring.
3. No sensitive or valuable media before credential rotation and independent recovery. Keep paid tests behind explicit approval and existing spend safeguards. Do not use inactive synthetic profiles for identity acceptance.

Passed 244 offline checks with PostgreSQL and isolated Chromium. A synthetic 1280 × 720, 15-second AAC speech source measured 25,539,624 bytes. The mocked Gemini transport decoded to the complete original bytes. Verification included original preservation, repeated request suppression, and incomplete analysis rejection. This does not validate the provider response or quality. The standalone fixture generator uses FFmpeg with libflite in the development environment only.
