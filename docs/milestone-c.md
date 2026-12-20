# Milestone C · Source import

## C1 manual image import

Development only. Apply media_assets migration 0004 using the README setup. Use the matching application version for recovery. Earlier versions cannot distinguish imported sources from dashboard test uploads. Restore PostgreSQL and private originals together. No new credentials, paid requests or production deployment.

1. Open Source media → Import media. Choose Use sample image. Select an active model, Direct review and Manual. Import the file.
2. Check preview, model, intended step and Unused status. Expand Source details and verify the source URL if supplied, fingerprint and original download. Refresh and sign in again to verify persistence.
3. Reupload the downloaded file. Expect rejection and one retained copy. Sign out and revisit the source page and download URL. Expect sign-in.
4. Try a new sample with Generation selected. Neither choice starts work or incurs charges.

One still PNG or JPEG at a time, up to 5 MiB, 12 megapixels and 6,000 pixels per side. The app stores an optional clean public HTTP(S) URL as text and never requests it. Omit query strings, fragments and credentials.

A source links its active destination, optional source URL and route to a private original with owner, timestamp, SHA-256 and audit events. Exact duplicate bytes across owner uploads are rejected. On ambiguous failures check recent imports before retrying. Follow the existing pending-file recovery procedure. Review latest first, 12 per page.

## Remaining C work

C4 provides read-only usage history. Automated workflow events follow in D and E. Bounded Instagram and TikTok retrieval requires provider terms, availability, pricing and cost checks first. Preserve manual import. No analysis, generation, publishing or live provider requests in C1.

## C1 evidence

90 automated tests passed against local PostgreSQL. Chromium imported and previewed synthetic samples at 1280, 390 and 320 pixels. The disposable restart and restore drill matched source metadata, owner audit link and original bytes. Signed-out access redirected to login. The owner passed all C1 checks and accepted C1. Consolidate live R2 validation before production deployment.

## C2 manual video import

Development scope is one original MP4 per import. Temporary validation limits are 25 MiB, two minutes, at most 7,200 frames, up to 1,920 pixels per side and 2,073,600 pixels total. Use H.264 or VP9 (added in C5e), 8-bit 4:2:0 with optional AAC audio. Duration is required. When the MP4 lacks a frame count, full decoding still enforces the frame limit. Other formats and multi-file imports remain deferred. Image limits are unchanged.

FFprobe checks container metadata and FFmpeg decodes to a null output with external data references disabled. The checks run locally with timeouts. Originals remain unchanged. Use short clips if validation times out. Record the original duration in milliseconds. The file, source and upload event use the existing verified storage transaction. Check recent imports before retrying uncertain saves. Only owners can play or download. Each byte-range request verifies the full bounded original, so frequent seeking may increase storage reads. No automatic playback or provider access.

1. Open Import media and choose Use sample video. Select an active model and Generation. Import the file.
2. Play and seek the four-second clip. Verify duration, model, route and unused status. Refresh and check playback again.
3. Download and reimport the exact file. Expect duplicate rejection. Sign out and revisit the download URL. Expect login.
4. Confirm earlier source images still preview. No generation, publication or platform import occurs.

Three development sample variants are available. The sample button cycles by source count. Previously saved variants can trigger duplicate protection. Use only synthetic files. Before production validate private R2 playback, download, integrity and recovery together with outstanding B and C1 storage checks. Verify the deployment image and runtime limits first. Keep production deployments manual.

C2 evidence — 92 automated tests passed on PostgreSQL. Chromium confirmed playback at 1280, 390 and 320 pixels. The synthetic restart and restore drill matched video bytes, duration, source association and upload event. The owner accepted C2 in development at `c2-review` (ebd88bb). Live R2 and production image build verification remain required before deployment. C3 follows below.

## C3 review

Development only. Apply media_assets migrations through 0007. Existing single imports remain standalone. The first source anchors each carousel. Subsequent slides link to it with unique positions. Each original retains its own hash, model, route and audit events. Restore the matching code, database and private files together.

1. In Import media, choose Use 3 sample images. Select One ordered carousel. Move slide 2 up. Select a model and route, then import.
2. Expect one carousel in order 2, 1, 3. Refresh and sign back in. Check the order and individual downloads.
3. Generate a fresh set. Choose Separate sources, remove one and import. Expect two independent entries. Check that an existing original in a batch blocks the whole import.
4. Confirm earlier single imports still open and signing out protects downloads.

Temporary limits are ten files per request and 25 MiB combined. Existing individual limits apply. Choose at least two files for a carousel. Image and video files can be mixed. Select files together. Reordering happens before submission. The same source details apply to all selected files. No generation or publishing starts.

Validate all files before reserving hashes. Commit all associations and upload events together after storage checks. Failed writes roll back the batch and attempt cleanup. Check recent imports before retrying uncertain writes and use the pending-file procedure for interrupted cleanup. Video validation is synchronous. Review timeout and memory limits before deployment. Live R2 validation remains required before release.

95 automated PostgreSQL tests passed including mixed media, duplicate rejection and mid-batch failure. Chromium verified reordering and reload at 1280, 390 and 320 pixels. The synthetic restart and restore drill matched carousel grouping, positions and bytes. Initial review completed.

C3 revision — 96 tests passed. Chromium verified carousel import without declarations at three viewport widths. The isolated restart and restore drill passed. The owner accepted C3 subject to removal of Credit. Credit was removed from imports and source details. Historical values remain private in the database.

## C4 revised

[Addendum v1.5](requirements/AI_Content_Pipeline_Functional_Requirements_Addendum_v1.5.md) removes manual entry and reuse confirmation. Apply migration 0009 with the matching code. Existing manual rows retain their original acknowledgment values for recovery only. They remain visible in history and cannot establish production success. A successful workflow gets one stable UUID per source and operation, indexed uniquely. Carousel history belongs to the cover. There is no usage write endpoint.

Verify imports, previews and downloads remain unused. Verify the retired endpoint returns 404. Use isolated fixtures for prior successes, cross-model reuse, repeated operation rejection and backup restoration until D and E supply qualifying events. Live R2 remains a pre-deployment check.

99 regression tests passed with PostgreSQL. The isolated restart and restore drill retained synthetic success history and carousel originals.

## C5a offline planning

Use Source media → Plan Instagram or TikTok search. No target is sent to Apify, persisted or fetched. Enter @sample, choose a category and estimate 50 results. Try a direct post URL for a one-result estimate. Check that Stories and Highlights explain the limitation. Return to manual import at any time.

Free plan USD estimates from public Actor metadata at this checkpoint. Refresh prices and schemas before enabling any run. These figures cover base results only. [Apify pricing](https://apify.com/pricing) lists $5 monthly Free usage. Remaining credit is account-specific and unchecked.

| Candidate and public schema | Base estimate for 50 | Limits and extras |
|---|---:|---|
| [Instagram posts](https://api.apify.com/v2/acts/apify~instagram-scraper/builds/default) | $0.135 | [Rates](https://api.apify.com/v2/acts/apify~instagram-scraper) $0.0027 per result. One directUrls entry and resultsLimit. Verify ordered children and expiring links. |
| [Instagram Reels](https://api.apify.com/v2/acts/apify~instagram-reel-scraper/builds/default) | $0.131 | [Rates](https://api.apify.com/v2/acts/apify~instagram-reel-scraper) $0.001 start plus $0.0026 each. Download adds $0.02 per reel. Leave transcripts, shares and downloads off. |
| [TikTok](https://api.apify.com/v2/acts/clockworks~tiktok-scraper/builds/default) | $0.186 | [Rates](https://api.apify.com/v2/acts/clockworks~tiktok-scraper) $0.001 start plus $0.0037 each. Minimum configurable maximum charge $0.50. Date filtering and video download each list $0.0013 per event. Verify photo posts and per-profile limits. |

The Instagram schema lists stories. Availability, Highlights and access requirements remain untested. No historical availability assumption. The planner records no saved searches. Date windows and ordering describe future local operations on the bounded set only. Check metadata availability before offering actual sorting. No global ranking claim.

Reviewed [Apify terms](https://docs.apify.com/legal/general-terms-and-conditions) and [acceptable use](https://docs.apify.com/legal/acceptable-use-policy). Restrict retrieval to authorized public access. No private access bypass, captured cookies, automated engagement or high-load crawling. Actor listing alone does not establish platform compliance. Verify applicable Instagram and TikTok terms and Actor conditions before live use.

C5b covers simulated adapters, preview metadata and explicit selection. Before any metered run require an approved test budget, durable reservation, duplicate protection, per-run caps, reconciliation, fresh pricing and server-side credentials. No automatic retries after ambiguous outcomes. Check real limits, file availability, carousel ordering and provider billing with controlled samples before accepting live integration.

Development verification — 102 automated tests passed. Both Chromium checks passed together at 1280, 390 and 320 pixels after restoring seeded test data between cases. No live provider or R2 calls.

## C5b simulated previews

Owner accepted C5a in development. C5b accepted in development. Estimate a search to see up to four fictional examples with local illustrations. Profile names never influence the examples. A post link limits the set to one. Date windows include today and custom bounds are inclusive. Missing metrics sort last with ties in sample order. Each carousel is one selection with numbered slides. Check two items and clear them. Changing the estimate resets selection. No source, usage, job or spending record is created.

The fixture fields exercise the display only. Actual Actor payloads, availability, platform IDs, duplicate matching, media retrieval, model assignment and routing for selected imports still need integration. Live Apify and production R2 validation remain pending.

Verification — 103 tests passed twice on fresh PostgreSQL test databases. Reusing the browser test database had lost seeded profiles, so run browser checks separately with fresh databases. Chromium selection and reset passed at 1280, 390 and 320 pixels.

## C5c selected sample imports

In development only, estimate @sample, select a single photo and a carousel, choose an active model and Direct review, then Import selected samples. Verify two Unused entries with the expected destination and route. Check the three numbered slides and private download. Repeat the same selection to verify duplicate rejection. Try TikTok with Generation. Neither route starts a job.

Only IDs in the server-generated preview set are eligible. The target is never saved as the origin of synthetic files. Fixtures use the same IDs across handles, local PNG illustrations and FFmpeg test patterns. A simulated filename prefix identifies the display label only. Source groups share one validated batch with existing private storage, fingerprint checks and upload audit events. A duplicate rejects the whole selection. Re-estimate and select only new items. Actual Apify ingestion, provider IDs, metadata reconciliation and live R2 validation remain pending.

Verification — 104 PostgreSQL tests passed. Chromium passed selection and reset at 1280, 390 and 320 pixels and imported a carousel at 320 pixels after correcting the counter to exclude dropdown options. No migration required.

## C5d offline spending safeguards

C5c accepted in development. C5d adds the PostgreSQL ledger and internal reservation and reconciliation functions. There is no live submission endpoint. Estimates, previews and sample imports never reserve funds. No production spending ceiling has been approved.

A stable job UUID can reserve once. Locking serializes budget decisions across processes. A search reserves its base estimate, increased to at least $0.50 for TikTok to cover its minimum configurable per-run limit. No extras are included. Outstanding reservations count against both UTC periods across rollovers. A failed or uncertain response keeps the hold until billing is confirmed. A confirmed zero releases the hold. Confirmed amounts replace holds in the original submission period, including amounts above the estimate. Never automatically retry an uncertain job.

Before live testing, validate current rates, provider limits and platform terms. Obtain approval for credentials and a test budget. Bind each confirmed search to one durable job, commit its reservation before submission, enforce the matching provider cap and record the run ID for reconciliation. Verify actual charges and handle uncertain outcomes before new submissions. These checks cannot control out-of-app spend or provider discrepancies.

Development evidence — 108 tests passed on fresh PostgreSQL, including simultaneous reservations, duplicate jobs, unknown and failed outcomes, invalid limits and overages. Migration 0010 applied locally. Live billing untested.

## C5e account setup

Owner accepted C5d offline safeguards. [Apify pricing](https://apify.com/pricing) lists the Free plan at $0 with $5 monthly platform usage and no card required. Confirm the account allowance separately. Both application limits remain at zero. No live runs or credential connection approved.

### C5e preflight

Owner subsequently approved controlled development tests against existing Free credits only, USD 1 per UTC day and USD 2 per UTC month. Apply only to the probe process. The dashboard showed $0 used out of $5. Authenticated run-list checks returned HTTP 200 and zero runs for all three candidates. The limited token received HTTP 403 for account limits. Keep account permissions narrow. Verify remaining allowance through the console before testing if usage changes.

The development-only probe reserves one job per Actor across restarts. Apify metadata lists minimum charge caps of $0.0027 for Instagram, $0.0073 for Reels and $0.50 for TikTok. Combined caps total $0.5100. Expected base total for one result each is $0.0110. Confirm platform access terms for the selected test material before starting. Submission, dataset access, actual charges, media availability and live import remain unverified. No production changes.

### C5e first live development checks

One submission per Actor. No repeat submissions. No production writes, source imports or usage events. Public test links and temporary media URLs are omitted.

- Instagram returned a matching carousel. Four JPEG files decoded in memory in the returned slide order. Three measured 4096 × 3069 and one measured 4032 × 3021. Each exceeds the 12,000,000 pixel import limit. Retain the existing limit pending review of a source-only increase. No silent resizing.
- Reels returned an error row with not_found after blocked requests. A successful Actor status alone cannot establish retrieval. The link's availability remains unknown. Use manual import or another accessible test item.
- TikTok failed with insufficient request queue permissions. Inspect narrow storage options before considering changes. No expanded access or retry authorized by this checkpoint.
- Apify reported USD 0.0027 for the carousel after a provisional zero and USD 0.0036 for the unsuccessful Reel. Development ledger corrected after rechecking. TikTok reported zero with no charged events. Its USD 0.50 reservation remains pending independent billing confirmation. The probe keeps provisional zero and unmatched event counts open. Account billing remains outside token scope.
- Added support for Instagram username-prefixed post links and plural reels links. The planner is still offline. Live R2, video retrieval and complete source ingestion are pending.

Regression evidence — 111 PostgreSQL tests passed, including delayed charges, error rows and link normalization.

### C5e controlled retests and source resolution

After the owner enabled storage creation, both the original TikTok run detail and run list showed zero usage with no charged events. Reconciled that hold at zero. One explicitly selected retest per failed video Actor requires a settled failure and uses a separate stable job ID. Duplicate attempts remain blocked.

- TikTok returned matching metadata and a decodable 1080 × 1920 JPEG cover for USD 0.0047. Video downloads were off and the media URL list was empty. MP4 remains unverified.
- The same Reel returned not_found again for USD 0.0036. Do not assume deletion. Await another accessible example.
- Total reported usage across five runs was USD 0.0146. No additional carousel run. All four existing JPEGs passed source validation in memory unchanged. No real files stored or production deployment.
- Applied the proposed 24 MP source ceiling in development only. 5 MiB and 6000 pixels per side still apply. Other uploads retain 12 MP. 113 tests passed including exact boundary, original download, oversize and duplicate retest checks.

### C5e direct video downloads

Opt-in development probes reserve a separate single job per video Actor with downloads enabled. The Reel estimate includes the $0.02 download event and the TikTok estimate includes $0.0013. Maximum reservations are $0.0236 and $0.50 respectively. Keep estimates in the offline browser scoped to metadata. Run success and usable media are verified separately.

TikTok matched the requested ID and returned a downloadable MP4. The source validator decoded the full 1,679,821-byte file at 720 × 1280, 14.8 seconds. Reported usage was $0.006. No video was imported into the source library or production. All 115 automated tests passed.

A different direct Instagram Reel returned no_items and no video. This does not establish whether the post was private. Apify updated the provisional $0.001 start fee to $0.0036. No automatic resubmission. Seven development runs total $0.0242. Keep manual upload available while direct Reel retrieval remains unverified.

### C5e direct Reel comparison

The dedicated Actor's three stored inputs matched the documented username array, canonical /reel/ links and one-result limit. Build 0.0.696 returned not_found twice for the first link and no_items for the second. The second had downloads enabled.

Compared the same two URLs once each through [Instagram Scraper](https://apify.com/apify/instagram-scraper) with directUrls, resultsType reels and resultsLimit 1. One capped request per previously settled input, USD 0.0027 each. The first returned not_found again. The second returned a matching shortcode and a video URL. A temporary in-memory download of 893,487 bytes passed full MP4 decode at 576 × 1024 and 10.542 seconds. No permanent imports or production changes. Total reported across nine runs was USD 0.0296.

Prefer the general Actor for individual Reel links. The offline planner now quotes this route. Profile retrieval remains unverified and keeps its separate estimate. The diagnostic comparison is explicit, never an automatic billable retry. Keep manual upload available for inaccessible items. Neither deletion nor privacy status can be inferred from provider errors. The comparison does not identify the internal provider failure. End-to-end live app import remains pending.

Regression evidence — 117 automated tests passed, including direct versus profile estimates, one-item caps and duplicate comparison prevention.

### C5e source MP4 compatibility

Owner approved VP9 after the third general Instagram Reel returned a fragmented MP4 without a declared frame count. Development validation passed against the existing result (1080 × 1920, 14.533 seconds, 3,130,241 bytes). The original run cost USD 0.0027, bringing ten runs to USD 0.0323. No new Actor run or media import occurred during revalidation.

Keep original bytes and optional AAC. Count decoded frames without rate conversion and stop at 7,201 to reject excess frames even when the header omits the count. Run `python manage.py test media_assets.test_video_codecs` with FFmpeg including libvpx and libx264. Check private playback in a VP9-capable browser and original download during acceptance. Browser support varies. Live end-to-end import and R2 validation remain pending.

### C5e individual Story links

See [v1.6](requirements/AI_Content_Pipeline_Functional_Requirements_Addendum_v1.6.md). The [general Actor build metadata](https://api.apify.com/v2/acts/apify~instagram-scraper/builds/default) reviewed at build 0.0.911 describes reducing Story URLs to usernames. Its example omits a numeric ID. Exact targeting and billing for ID links remain unverified. No live Story run was made.

Development check — submit a numeric Story URL with a high maximum. Expect a single Story limitation notice, manual import guidance and no provider request. Before enabling retrieval, verify a provider accepts the ID, charges only for the intended scope and returns the exact item on an account with multiple active Stories. Reject mismatches and unavailable results without broader retries.

## C5e revised discovery review

[Version 1.7](requirements/AI_Content_Pipeline_Functional_Requirements_Addendum_v1.7.md) supersedes conflicting earlier C5 notes. Start from a86894a. Earlier acceptance and historical evidence stand.

| Area | Evidence and decision |
| --- | --- |
| C1–C4 | Reuse validated files, private storage, fingerprint checks, grouped slides, model and route. Keep usage automatic after future qualifying success. |
| C5a–c | Existing planner mixes accounts and links, caps before filtering and uses small synthetic results. Keep as offline diagnostic. New account page filters dates and type before newest-first cap and local ranking. Both share selected sample import. |
| C5d | Keep reservations, actuals and duplicate job protection. Live limits still stop at 500 and use existing budgets. Offline estimates up to 1,000 confer no live authorization. |
| C5e direct | General Instagram retrieved a carousel and two of three Reels. Dedicated Reel actor missed both earlier examples. Prefer general for individual Reels provisionally. TikTok video worked after storage setup. No reliability percentage or profile coverage inferred. Live UI import, TikTok photos and provider-backed previews pending. |
| Discovery | Offline only. Owner-scoped process cache retains synthetic rows for 15 minutes. Usage labels and illustrations are examples. No real source links, media previews or history joins yet. A cache miss only regenerates fixtures. Live jobs must reconcile before retry even after cache expiry. |
| Stories and models | Individual Story guard retained. Highlight browsing and saved reference accounts are pending. Destination mappings remain separate. |

### Provider review

Public Apify build schemas reviewed without running actors. [Instagram](https://api.apify.com/v2/acts/apify~instagram-scraper/builds/default) 0.0.911 and [Reels](https://api.apify.com/v2/acts/apify~instagram-reel-scraper/builds/default) 0.0.696 list onlyPostsNewerThan. Neither exposes a matching upper bound. A recent-results cap followed by local filtering can miss October entirely. Do not promise efficient arbitrary windows. [TikTok](https://api.apify.com/v2/acts/clockworks~tiktok-scraper/builds/default) 0.0.677 lists oldestPostDateUnified, newestPostDate, profileSorting and excludePinnedPosts. Verify inclusive dates, ordering, actual billing and photo coverage live before relying on these fields.

Current base estimates per 50 items are USD 0.1350 general Instagram, 0.1310 dedicated Reels and 0.1860 TikTok. Mixed feeds and filtered searches may differ. Neither exact costs nor metric accuracy for account retrieval have been verified. Prefer existing actors if evidence supports them. Avoid optional paid metrics.

### Development acceptance

Run `uv run --locked --env-file .env python manage.py test`. In Source media → Content Discovery, try @demo and all available history. Expect eight Instagram examples or four TikTok examples. Choose Custom to reveal both inclusive dates. Last year means a rolling 365 days. Verify that switching rank to comments and hiding used examples keeps the retrieval count unchanged. Select a photo or carousel and an active model, import for review, and verify order and unused status. Repeat to check duplicate rejection. The ten-file and 25 MiB combined import limits still apply. No live calls, migration or deployment required.

## C5e individual URL import from saved results

Owner accepted the offline discovery preview at 1f637c4. Individual URL Import is the next development increment. No change to earlier checkpoints or production. The development page uses reconciled single-post results only. No submission or automatic retry is available. The owner can check a URL, verify the original post, choose a model and route, and import the complete selected post. No usage event is recorded.

For private development staging set C5_TOKEN_FILE to a restricted token file outside Git and C5_RESULT_FILE to a new path in a private temporary directory outside the repository. Run from the project root:

```sh
PYTHONPATH=. uv run --locked --env-file .env python scripts/stage_results.py
unset C5_TOKEN_FILE
uv run --locked --env-file .env python manage.py runserver 127.0.0.1:3000 --noreload
```

Keep the snapshot private like a credential. It contains expiring signed media URLs. Remove after testing. Staging reads existing run metadata, input and output only. Recreate with a fresh filename if needed. The server needs only the snapshot path. Failed or expired lookups require manual fallback. The owner-only page signs a 15-minute selection tied to the URL, owner and run. Only explicit import downloads media. Exact IDs, approved HTTPS hosts, no redirects, normal byte and decode limits, file deduplication and private storage apply.

Isolated Django client check passed for the four JPEG carousel slides, two Reels including VP9 and one TikTok MP4. Used a disposable PostgreSQL test database and temporary private local storage. Download bytes matched all seven files, ordered positions matched, owner preview endpoints responded, anonymous previews redirected and usage remained empty. No new Actor runs. Browser playback, live R2, unseen links, TikTok photos, Stories and Highlights remain unverified. This is a metadata review with a link to the original. Inline provider previews remain pending.

Acceptance — open Source media → Individual URL Import. Check one previous successful link and verify its count. Check a profile or Story and an unknown post and confirm manual fallback. Use synthetic fixtures for persistent development imports. Run the offline suite with `uv run --locked --env-file .env python manage.py test`.

### Owner review and display time

Owner confirmed the saved-result URL import interface at 738b0b4. New-link retrieval and other pending C5 checks remain open. Site timestamps and discovery calendar days follow America/New_York (EST in winter, EDT in summer). Stored instants and UTC spending windows stay unchanged. No data migration is required.

### C5e live Instagram links

The owner distinguished single-post retrieval from account research. The earlier missing-result message came from a snapshot lookup before any provider call. In development, the URL page now checks staged results and previous runs first. For new Instagram post or Reel links it offers a separate signed estimate and retrieval button. A single shortcode uses one persistent job across URL aliases. Pending and uncertain submissions must be reconciled. Never resubmit automatically. Rechecking an existing run reads status or results without starting an Actor. First-generation diagnostic jobs remain separate from this ledger key, so keep their successful snapshot loaded.

Start the development server with C5_TOKEN_FILE pointing to a protected temporary token file, C5_RESULT_FILE pointing to the previous snapshot, DAILY_SPEND_USD=1 and MONTHLY_SPEND_USD=2 only within the approved free-credit allowance. Omit the token to disable live retrieval. The backend reserves USD 0.0027 per general Instagram run with one item and a provider charge limit. Verify free allowance separately. Production remains disabled.

Acceptance — check a new URL for a free estimate. Retrieve once and check again if pending. Verify identity, video cover where available, file count, destination model and route. No originals are downloaded until import. Existing links reuse the provider run even after the 15-minute process cache expires. Signed CDN links can expire and require manual import. Restricted items show an explanation and recorded cost. No account scan or login workaround. TikTok remains saved-only. Live photo and carousel submissions, inline playback, Stories, Highlights and R2 still need validation.

Three owner-supplied Instagram URLs cost USD 0.0081 total, including one age-restricted post. Two returned exact video IDs (15.124 and 9.124 seconds). An isolated development database and temporary private store verified both imports, byte-identical downloads, owner-only cover and media endpoints and empty usage history. Cumulative ledger USD 0.0404 across 13 runs. Run offline regression with `uv run --locked --env-file .env python manage.py test`.

### C5e TikTok individual links

Owner moved on from Instagram with manual fallback for restricted posts. The development URL page now handles full TikTok video and photo links using the same opt-in configuration as Instagram. Stage prior results with the updated script to include covers. Use Check link before Retrieve from TikTok. Check again while pending. Short redirects, profile URLs and automatic retries are excluded.

The [Clockworks schema](https://api.apify.com/v2/acts/clockworks~tiktok-scraper/builds/default) reviewed at 0.0.677 provides postURLs, shouldDownloadVideos and slideshowImageLinks. Submit one post with related scraping disabled. The [free tier estimate](https://api.apify.com/v2/acts/clockworks~tiktok-scraper) is USD 0.0047 for a photo post or 0.0060 with video download. The minimum configurable maximum is USD 0.50. Reserve that amount until billing settles. Never bypass daily or monthly ceilings.

Reuse one ledger job per TikTok post ID. Verify exact account and ID, and constrain video downloads to the run's own Apify store. For explicit slideshows accept the equivalent video permalink, retain supplied order and require 1–10 supported images from approved TikTok CDN domains. Keep expiring links server-side. Validate original bytes and record the requested URL only on explicit import.

Evidence — replayed the previous paid TikTok video run against an isolated database and private temporary storage. Cover and media access checks passed. The original 1,679,821 bytes matched the download, duration 14.8 seconds, usage unchanged. No new charge. The automated suite covers mocked new submissions, duplicate protection, insufficient budget, carousel order and CDN rejection. Fresh photo results remain pending.

Acceptance — use one new full video link and one photo link. Verify estimates before retrieval, matching cover and counts, no duplicate charge on recheck, correct destination and ordering, private playback and unused status. Live R2 stays deferred until predeployment validation.

A fresh owner-provided TikTok video passed through the live development form with tracking parameters removed. Replayed that run in isolated storage and verified the private poster, exact original download (1,113,775 bytes), 10.3-second MP4, owner-only preview endpoint, route and unused status. Browser playback remains a user check. The first result showed USD 0.0047 before Apify added the download. Rechecked matching charged and accounted events and corrected the ledger to USD 0.0060 (cumulative USD 0.0464). An MP4 result now retains its reservation pending the video-download event. Missing charges require reconciliation, never a duplicate run.

Owner confirmed TikTok video and photo carousel imports in development at 1ead06a. The carousel ledger shows a successful USD 0.0047 retrieval and the source records contain positions 1 through 3. No duplicate run was needed. Live account discovery remains separate.

### C5e live account review

Development only, awaiting owner review. Use the existing protected C5_TOKEN_FILE and approved daily and monthly ceilings. No schema change. Offline samples require no credential. Production remains on A5.

- Passed in development on December 20 Eastern. Seven days ending December 20, all feed, maximum 50. Instagram @giannabonacorso returned one 12-slide carousel for USD 0.0027. TikTok @crazyjamjam returned 20 videos for USD 0.1010 including 20 filter events. Both rendered and one authenticated thumbnail per platform returned HTTP 200. No permanent import in these trials.
- Review live search shows an estimate or the existing result. Only Retrieve account results starts a new search. Confirmations expire after 15 minutes. Reuse the same platform, account, resolved dates and maximum to rerank or filter without another run. Changing the day can create a new scope. The 15-minute server cache falls back to reading the existing dataset. Missing datasets, expired media links and uncertain billing require review. Never automatically purchase a replacement. Pending charges retain their reservation.
- Instagram uses posts and a lower date bound. TikTok uses latest profile results with downloads off. Dated TikTok estimates include USD 0.0013 extra per result and reservations have a USD 0.50 minimum. Existing spending ceilings may block large requests. Only ranges ending today are available live. Three TikTok pins appeared despite exclusion. Sort by actual publication time within the sample. Type filters operate on the capped mixed feed and can underfill. Exact newest eligible coverage, historical bounds, metric accuracy and larger samples remain unverified.
- Selected imports reuse the private file checks. Batch maximum 10 files and 25 MiB including all slides. Oversize groups stay intact and unavailable. Open original for playback. TikTok video originals require separate individual review if missing. No use event on import. Offline tests cover signed selection, duplicate prevention, budget checks, delayed billing, ranking reuse and ordered mixed groups. Live selected imports, inline playback, recovery and live R2 remain outstanding.
- Owner check on the trial date. Choose either account above, seven days, all feed, maximum 50. Review, change ranking and display count, review again and verify the same recorded cost. Check the carousel limit and TikTok cover links. Stop at a new estimate if only reviewing.

### C5e carousel and date review

Owner confirmed the recent TikTok grid and original links. Retain Open original for viewing. This increment supersedes earlier ten-file and TikTok end-date restrictions.

- Passed in disposable PostgreSQL and temporary private storage. Reused the Instagram account dataset and selected the 12-slide carousel through the discovery form. Verified positions 1–12, common cover, authenticated original downloads matching all 8,069,111 bytes, anonymous redirects and no use events. No additional Instagram run or lasting library changes.
- Manual, direct, sample and account imports allow 20 files per batch, with 25 MiB total and existing per-file limits. Migration 0012 widens the position constraint. Do not reverse it with positions above 10 present. Preserve groups intact. Regression checks include 20 ordered files and rejection at 21.
- Passed one live Clockworks historical comparison. TikTok @crazyjamjam, Dec 16–17 2026 Eastern, maximum 50, all feed. Exactly the same nine IDs as the matching subset of the Dec 14–20 trial. Four on the first date and five on the second. Recorded USD 0.046 from free credits, cumulative development ledger USD 0.2068. Saved result replay and a representative thumbnail passed. Both daylight-saving transitions tested offline. Deep history and exhaustive newest-first coverage remain unverified.
- Instagram still lacks an efficient historical end bound. Block those live requests before spending. Retain manual fallback. No deployment. Live R2 and recovery checks remain pending.

### C5f Highlights offline review

Development only at /sources/stories/. Open Stories & Highlights from Source media. Enter a username or profile URL, browse both fictional collections, play the sample clip, select one or multiple items, choose an active model and route, then import. Verify separate private sources, unchanged usage and duplicate rejection. Every handle shows identical fixtures and saving creates no association with a real account. No network retrieval or spending. Owner review pending.

The [official actor schema](https://api.apify.com/v2/acts/apify~instagram-scraper/builds/default) has a stories enum value with a blank label. Its documented inputs do not establish collection enumeration, exact Highlight retrieval or exact Story retrieval. No live support claimed. Keep manual file import available. Never silently widen a Story link to the full account. Current Stories remains deferred. Before adding any dedicated actor, validate per-collection scope, media identity, costs and permissions with owner approval.

### C5f official Instagram live validation

Owner confirmed offline review. Development trials on @nba with apify/instagram-scraper cost USD 0.0027 each. Profile details indicated a public Story but returned no Highlight collection list. The stories request succeeded at the provider level yet returned an April 25 feed video with a /p/ permalink. Failed Story identity validation. No imported media. These checks do not establish that all profiles behave identically. Never accept feed rows as Stories or substitute an account-wide lookup for an individual link.

Manual import now sits separately from the header copy. Isolated Chromium checks passed at 320, 390 and 1280 pixels with dark green text on white and a visible focus outline. All 145 automated tests passed. Dedicated Highlight list and collection retrieval remain unverified.

### C5f dedicated Highlight validation

Owner authorized a development test of [Instagram Highlights Scraper](https://apify.com/khadinakbar/instagram-highlights-scraper). Two bounded live runs passed on @nba. Listing with includeStories and includeActiveStories disabled returned three named collections and three readable JPEG covers for USD 0.00605. Supplying only one highlightIds entry with a four-item cap returned three photos at positions 1–3 for USD 0.00905. All matched the requested Highlight ID and owner. The USD 0.01510 total includes both startup fees. The initial terminal amounts showed only startup fees. Rechecked both runs and corrected the ledger against final accounted events. Require event counts matching delivered items before releasing reservations.

Replayed the three originals through the private importer in disposable PostgreSQL and temporary storage. All three authenticated downloads matched byte for byte, anonymous requests redirected and usage stayed unchanged. No development library additions. No video appeared in this sample. Live video, Current Stories, exact Story links and live workspace integration remain untested. Feed discovery stays on the official actor.

### C5f Highlight video trial

Reused the @nba list. XMAS returned two photos (USD 0.00605). ACCESS yielded five videos (USD 0.01505). Combined dedicated actor cost including the earlier list and photo trial was USD 0.03620. Verified the account and selected Highlight ID. Each 720 × 1280 clip (6.011 to 60.115 seconds) passed private import in disposable PostgreSQL, byte comparison, signed-out denial, partial response and full FFmpeg decoding. Usage stayed unchanged. A Chromium test played and sought through the first private preview response in memory. The trial exercised the importer separately from the offline UI. Current Stories and live workspace integration remain pending.

### C5f live Highlights workspace

Development only. Open /sources/stories/, enter a username or profile URL and choose Review Highlights. A new list retrieves up to 25 collections. Opening an uncached collection requests only its ID and up to 100 items. Separate 15-minute signed confirmations show the start fee plus maximum event cost (USD 0.05005 list, USD 0.30005 items). The shared ledger reserves before submission. Check progress reads the existing run. Delayed billing retains the reservation until item counts match. Existing smaller validation scopes are reused and show their original limits. The server caches results for 15 minutes and reads the same dataset after eviction. Expired datasets or media may require manual import. No automatic paid refresh.

Check collection ownership, Highlight ID and each media ID against the Story permalink. Covers, thumbnails and video requests use owner-scoped temporary keys. Playback fetches and validates a complete bounded clip on demand before serving byte ranges. Select up to 20 individual items and 25 MiB per private import. Each retains its Story link and remains unused.

Passed 148 tests. Replayed four previously billed NBA datasets without submission. Three covers and representative thumbnails loaded. Disposable private imports saved two photos and one video, all unused. Anonymous video requests redirected. Chromium played a clip and updated selection count, with no horizontal overflow at 390 or 1280 pixels. New submission and billing-delay paths tested with doubles. No production release. Owner review pending.

Acceptance check: enter nba, choose Review Highlights, open ACCESS and play any video. Check one box and clear it. No purchase is necessary. Stop if a new estimate appears. Current Stories and direct Story or Highlight URL input remain separate work.

### C5f direct collection links

Owner accepted live Highlights browsing at 50c203c. Individual URL Import now accepts HTTPS Instagram /stories/highlights/<numeric ID>/ links and strips sharing parameters. Review goes straight to the collection scope. Check the returned collection, consistent account and item permalinks before showing media. Reuse the same job as account browsing. New requests require signed price confirmation. Chromium replay displayed five saved ACCESS videos without a new run.

The [actor schema](https://api.apify.com/v2/acts/khadinakbar~instagram-highlights-scraper/builds/default) supports account-wide current Stories and specific Highlight collections. No exact current Story input was documented. Individual Story links keep the manual fallback without requesting an account. See C5h for the subsequent account tab. At the reviewed free-tier rates a lookup plus ten stories would cost about USD 0.04105 with one start event. Expiring links need independent freshness checks. No live Current Stories run in this increment.

### C5g Reference profiles

Under a model open Reference profiles. Save an Instagram or TikTok username or matching HTTPS profile link. Only the model association, platform and normalized username are stored. Derive the canonical URL when rendering. Copy link uses the browser clipboard with selectable text fallback. Opening a link is an explicit external navigation. No background lookups, publishing mappings or API requests. Remove affects only that model's bookmark.

Development migration profiles 0007 applied. Chromium verified save, copy and removal with no horizontal overflow at 390 and 1280 pixels. Automated checks include duplicate normalization, model isolation, malformed links, access control and zero Apify activity. Owner confirmed the NBA bookmark test. Production unchanged.

### C5h Current stories

Owner confirmed C5f direct Highlight and C5g reference profile tests with NBA. Approved an account-wide tab inside Stories & Highlights. Highlights remains the default. No new route, infrastructure or actor. Single Story links never trigger account searches.

Review one public account. Confirm only after reviewing the maximum. The existing actor requests active stories only, disables costly fallback and caps results at 100. At the reviewed free-tier rates one start plus one answered lookup and 100 items costs USD 0.31105. Empty searches can still cost money. Provider limits or inaccessible accounts can leave results incomplete. Reuse each search for 15 minutes and keep pending runs until reconciled. Recheck expiry on import. Select up to 20 items within the shared size cap. Imports stay unused.

Passed in development with 153 offline PostgreSQL tests and Chromium checks of tab switching, NBA estimate and layout at 390 and 1280 pixels. Live current stories untested. For acceptance review nba, confirm once within the free allowance, check progress and verify available previews and selection. Verify expiry independently when possible. No production release.

### C5i Instagram discovery previews

Owner confirmed C5h Current stories at b588ec8. A simulated six-minute advance verifies an expired selection cannot trigger a download or another actor request.

In Content Discovery a single Instagram video with a validated CDN link now uses the existing private player. Playback requests the media on demand. The checkbox stays separate. Expired or unsupported links retain Open original. TikTok retains the original link to avoid a chargeable media lookup. No permanent import or use event on playback.

Development review pending. Open a saved Instagram video search and play a preview. Verify the selection stays unchanged and the original link still works. Live links can expire.

154 offline PostgreSQL tests passed, including synthetic MP4 range playback and expired preview rejection. No live playback claim.

### C5i review

Owner confirmed inline Instagram playback and reported a transient settlement message. Overlapping polls can both read an unsettled job. Return the original settlement for identical outcomes and amounts under the existing lock. Inconsistent bills remain blocked. Check progress disables during submission. Expand video enlarges the same player within the page. Escape or Return to grid restores it.

154 offline PostgreSQL tests passed. Chromium verified the linked account layout at 390 and 1280 pixels and expansion with an isolated player fixture. Owner confirmed inline playback but reported that Expand video still failed in Cloud Desktop. The cause is unconfirmed. Retest in a regular browser once Discovery is available on the deployed website. Verify expansion, uninterrupted playback and return to the grid with selection unchanged. No new provider run or deployment.

## Milestone C development acceptance review

C1–C4 cover private manual images, video, ordered carousels and shared history. C5 adds individual URLs, account discovery, Highlights, current stories and reference profiles. Owner confirmed inline Instagram playback. Expanded playback is deferred to the hosted site.

The offline TikTok selection test follows two search results through one selected clip, signed confirmation, a pending run, settlement, private MP4 import and replay. It verifies the requested post, destination, review route, single download, one recorded clip charge and unused state. Provider responses and media are synthetic. Separate live evidence covers individual TikTok imports and the account grid. A live selected TikTok import from that grid remains unverified.

Disposable PostgreSQL restart and restore passed with local private media, ordered sources, model references, bookmark, settings history, usage history and both settled and unresolved spend records. Sessions were excluded. This does not validate production backups or R2.

Carry forward sample-based ranking and provider coverage limits. Instagram history must end today. Individual Story links use manual fallback. TikTok video previews use the original link. Live R2 validation and production recovery checks remain before deployment. Rotate credentials and establish independent retention before valuable content.

Pending owner acceptance of C. Proposed D1 begins with separate image and video workspaces, model and master image selection, source preview and editable manual input. No generation submission or new paid service in that first step.

## Owner decision

The owner formally accepted Milestone C at the 6d0290f review and authorized [D1](milestone-d.md). Carry the review limitations forward. Consolidate live storage and integration checks before deployment.
