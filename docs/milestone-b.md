# Milestone B · Model management

Foundation is accepted at `a5-accepted`. B1 implements the profile portion of [Phase 00](requirements/AI_Content_Pipeline_Functional_Requirements_v1.0.md) under [addendum section 5](requirements/AI_Content_Pipeline_Functional_Requirements_Addendum_v1.1.md). Stop for review after each step.

## B1 · Owner review

Follow [development setup](../README.md). Run migrations once per development database. The seed is forward-only to prevent accidentally removing or renumbering identities. Recover via a compatible backup if necessary. No new settings or credentials. Never apply these migrations to production without release approval.

1. In Cloud Desktop visit `http://127.0.0.1:3000/`, sign in with the development owner and choose **Manage models**.
2. Select M01 Bailey Hayes and M03 Allison Bennett. Verify switching changes the editor. M02 stays retired.
3. Create a fictional test profile. Check its permanent code, rename it and make it inactive. Refresh and verify its status, code and recent changes. Reactivate it. Test profiles remain in development.
4. Try a blank name and a name already used with different capitalization. Both should fail. Verify the two original profiles are unaffected.
5. Sign out and reopen the profile URL. Sign-in should be required.

One owner manages a shared catalog. Selection is explicit in each page URL so editing one tab cannot change another tab's target. Each edit and its history entry commit together. Only the last five saved changes are displayed. Seeded names originate in the migration. Numeric PostgreSQL keys render as permanent M codes, can have gaps and never use 2. There is no delete route. Inactive profiles remain available for management. Later jobs must recheck active status. Test with `uv run --locked --env-file .env python manage.py test --shuffle`.

## Reference and mapping sequence

- B2 associates six approved originals per active profile by permanent profile key, pose and immutable reference version. Preserve bytes, history and private access. Test cross-profile access, replacement, recovery and separation from Foundation test media. Never regenerate the originals. Use synthetic fixtures until the safeguards in the [backlog](backlog.md) are met.
- B3 settings now use Upload-Post account mappings. Preferred reference categories were retired. Verify separation and inactive handling without live integrations. Later D workflows should pin exact reference versions. No generation or account publishing in B.

## B1 evidence

73 automated tests passed on isolated PostgreSQL. Chromium completed sign-in, selection, status changes, creation and width checks at 1280, 390 and 320 pixels on a disposable database. Development migrations applied and the migration check passed. Anonymous access redirected to login. The owner confirmed all ten development acceptance checks passed at b1-review, including M02 retirement, stable identifiers, status persistence, history, duplicate prevention, profile separation and signed-out access denial. No production changes.

## B2 review

Use the development server from the [README](../README.md). Run the standard migration command to apply profiles 0003. No new services, dependencies or settings. No production release. Use synthetic images only.

1. Open Manage models, Bailey Hayes, Master references. Use sample image then Save reference in each of the six categories. Verify 6 of 6 after refresh.
2. Choose another sample under Face close-up. Replace it. Open File details and download both versions. Confirm the two different version labels in the downloaded images. Reuploading one of them should be rejected.
3. Open Allison Bennett. Confirm no Bailey images appear. Save one sample here. Confirm the first model retains its six categories and history. The Foundation gallery should contain neither model's images.
4. Copy a download link to a private window. Expect sign-in. Inactive profiles allow viewing existing versions only.

### Design and limits

Each successful upload creates a new immutable-in-the-UI association between a permanent profile ID, one of six poses, a sequential version and a unique private file. Latest successful version wins. Preserve all previous originals. The profile row lock and expected prior version prevent stale replacements. Storage verification, audit and association complete before the new version becomes visible. Interrupted pending objects use the existing cleanup procedure. File IDs, counts and checksums stay in the database. Never treat a preview or temporary URL as a master.

The existing owner-wide duplicate rule rejects identical bytes even under another category, profile or Foundation upload. No deletion or promotion of previous versions is included. One still PNG or JPEG per submission, 5 MiB, 12 MP and 6,000 pixels per side. Batch uploads, WebP and limit revisions remain in the backlog. Future generation must check active status and pin explicit versions. B2 performs no generation or provider selection.

For recovery, restore the reference table with media records, audit and private originals. Never run a pre-B2 build against a populated B2 database because its gallery cannot distinguish references. Use a matching snapshot and code revision.

### Evidence

80 automated tests passed with PostgreSQL, including simulated R2, corruption, stale replacements, access control and failed writes. Chromium used disposable data to verify upload, replacement and old-version download at 1280, 390 and 320 pixels. The isolated restart and restore drill verified both synthetic face versions, audit links, exact original bytes, profile isolation and signed-out denial. The owner accepted B2 in development at b2-review. B2 live R2 testing and production deployment remain pending.

## B3 review

[Owner revision v1.2](requirements/AI_Content_Pipeline_Functional_Requirements_Addendum_v1.2.md) supersedes the initial b3-review library scope. Apply profiles migrations through 0005 in development. The original text table remains mapped as ArchivedText for recovery only. No text editors, library routes or active text defaults remain. Preserve this table, profile data, references, mappings and history together in backups. Existing audit entries may mention earlier text saves.

1. Choose M01 → References & accounts. Confirm only reference preferences, Instagram mapping and recent changes appear.
2. Select available categories, save and refresh. If needed, add a sample master image first. Check that clearing selections persists too. Preferred categories follow the latest version. D will record exact versions used.
3. Save fictional Upload-Post IDs demo01 and ig01. Confirm Draft · Unverified. Switch to M03 and verify isolation. Reusing ig01 with demo03 should fail. Save demo03 and ig03, clear M03's mapping and verify M01 is unchanged.
4. Check recent changes after sign-in, inactive profile view-only behavior and signed-out protection.

Each model can reserve one Instagram destination. Both IDs must be unique within their respective columns. Publishing verification remains deferred. No production changes. Stop before C for owner review.

Revised review evidence — 85 PostgreSQL tests passed. Chromium checked the simplified page and draft save at 1280, 390 and 320 pixels. Synthetic restart and restore checks preserved category selections, mappings and audit history.

## B3 additional master references

The owner expanded the six standard categories to allow more named master images per model. Apply profiles migration 0006. The six original keys and existing preferences stay unchanged. Extra categories use a stable extra: prefix plus a unique normalized name within the profile. Each name is fixed after creation. Use a distinct name for another angle or variant. Replacement preserves prior versions, audit links and the preferred selection. Restore matching code and database together because older versions only support six keys.

In development select Master references → Add master reference. Enter a name up to 48 characters and use a sample image. Add a second named image. Confirm both are selectable in References & accounts, persist after reload and stay separate from other profiles. Replace one and verify the earlier version downloads. Try a duplicate name and expect rejection. File restrictions and private storage remain unchanged. Future provider input limits are independent of the number saved.

86 automated tests passed. Chromium added and selected extra references at 1280, 390 and 320 pixels. Disposable PostgreSQL restart and restore matched the extra original and preferred selections. The owner accepted revised B3 including additional master references at `db8d7c5`. Milestone B is closed in development. Live R2 testing for these changes remains pending. Production stays on A5. Milestone C awaits authorization.
