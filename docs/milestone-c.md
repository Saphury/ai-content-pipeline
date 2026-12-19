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

Manual use and intentional reuse are covered by C4. Automated workflow events follow in D and E. Bounded Instagram and TikTok retrieval requires provider terms, availability, pricing and cost checks first. Preserve manual import. No analysis, generation, publishing or live provider requests in C1.

## C1 evidence

90 automated tests passed against local PostgreSQL. Chromium imported and previewed synthetic samples at 1280, 390 and 320 pixels. The disposable restart and restore drill matched source metadata, owner audit link and original bytes. Signed-out access redirected to login. The owner passed all C1 checks and accepted C1. Consolidate live R2 validation before production deployment.

## C2 manual video import

Development scope is one original MP4 per import. Temporary validation limits are 25 MiB, two minutes, at most 7,200 frames, up to 1,920 pixels per side and 2,073,600 pixels total. Use H.264 8-bit 4:2:0 with optional AAC audio. Unindexed or fragmented clips without duration and frame counts can fail validation. Other formats and multi-file imports remain deferred. Image limits are unchanged.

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

## C4 review

Use development fixtures only. Apply migration 0008. Existing imports start unused. No new services, production changes or paid calls.

1. Import a sample or open an unused source. Preview or download it and verify it stays unused.
2. Choose Record use. Confirm the selected model and phase, then record the first use. Check the name, phase, date and manual status in history.
3. Return to Recent imports and check Previously used. Open History and reuse. Select another active model and submit without confirming. Verify rejection, then confirm intentional reuse and submit once. Check both entries after signing in again.
4. A carousel shares one history for its entire ordered set. Separate imports have independent histories. A stale tab or repeated submission cannot add another entry without a fresh review.

The manual log records the actor, immutable source association, destination identity and name at entry, phase, timestamp and reuse confirmation. It leaves original import preferences and files unchanged. PostgreSQL locks the source and enforces unique sequence numbers. After an uncertain response reopen history before retrying. Restore the usage table with sources and originals.

A manual entry records workflow use only. No provider job runs. D and E must connect real workflow entries to actual job references and statuses when available. Future provider results should look up earlier use by stable identity before import. No automatic source retrieval in C4.

100 PostgreSQL tests passed including repeated submissions, access controls and historical model names. Chromium verified first use, rejected unchecked reuse and confirmed reuse after reload at 1280, 390 and 320 pixels. The isolated restart and restore drill matched carousel usage history and originals. Live R2 remains pending before release.
