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

## Remaining steps proposed for review

- B2 associates six approved originals per active profile by permanent profile key, pose and immutable reference version. Preserve bytes, history and private access. Test cross-profile access, replacement, recovery and separation from Foundation test media. Never regenerate the originals. Use synthetic fixtures until the safeguards in the [backlog](backlog.md) are met.
- B3 adds model defaults, reusable prompts and captions, and configurable Zernio account associations. Verify separation and inactive handling without live integrations. Later D workflows should pin exact reference versions. No generation or account publishing in B.

## B1 evidence

73 automated tests passed on isolated PostgreSQL. Chromium completed sign-in, selection, status changes, creation and width checks at 1280, 390 and 320 pixels on a disposable database. Development migrations applied and the migration check passed. Anonymous access redirected to login. The owner confirmed all ten development acceptance checks passed at b1-review, including M02 retirement, stable identifiers, status persistence, history, duplicate prevention, profile separation and signed-out access denial. No production changes.
