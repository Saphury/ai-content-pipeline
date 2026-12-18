# Milestone C · Source import

## C1 manual image import

Development only. Apply media_assets migration 0004 using the README setup. Use the matching application version for recovery. Earlier versions cannot distinguish imported sources from dashboard test uploads. Restore PostgreSQL and private originals together. No new credentials, paid requests or production deployment.

1. Open Source media → Import images. Choose Use sample image. Select an active model, Direct review, Manual and ownership for this synthetic sample. Add fictional credit notes. Confirm authorization and import.
2. Check preview, model, intended step and Unused status. Expand Source details and verify rights, notes, fingerprint and original download. Refresh and sign in again to verify persistence.
3. Reupload the downloaded file. Expect rejection and one retained copy. Check a fresh sample without authorization is blocked. Sign out and revisit the source page and download URL. Expect sign-in.
4. Try a new sample with Generation selected. Neither choice starts work or incurs charges.

One still PNG or JPEG at a time, up to 5 MiB, 12 megapixels and 6,000 pixels per side. The app stores an optional clean public HTTP(S) URL as text and never requests it. Omit query strings, fragments and credentials. The owner declares permission for the selected use. The app cannot establish legal rights independently.

A source links its active destination, attribution, permission and route to a private original with owner, timestamp, SHA-256 and audit events. Exact duplicate bytes across owner uploads are rejected. On ambiguous failures check recent imports before retrying. Follow the existing pending-file recovery procedure. Review latest first, 12 per page.

## Remaining C work

Video, ordered multi-file and carousel import, multi-selection, intentional reuse and production usage history remain pending. Bounded Instagram and TikTok retrieval requires provider terms, availability, pricing and cost checks first. Preserve manual import. No analysis, generation, publishing or live provider requests in C1.

## C1 evidence

90 automated tests passed against local PostgreSQL. Chromium imported and previewed synthetic samples at 1280, 390 and 320 pixels. The disposable restart and restore drill matched source metadata, owner audit link and original bytes. Signed-out access redirected to login. The owner passed all C1 checks and accepted C1. Consolidate live R2 validation before production deployment.
