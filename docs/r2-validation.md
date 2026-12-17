# A4 · Live Cloudflare R2 validation

**Open.** The owner approved all A4 Cloud Desktop development tests. The owner confirmed account verification and R2 activation. Live object tests passed on 17 December 2026. Token revocation and formal acceptance remain pending. No R2 result can be inferred from the [offline tests](a4.md). A5 stays on hold until all live checks pass and the owner formally accepts A4.

## Billing and policy review

Reviewed Cloudflare's published terms and rates on 16 December 2026. Rechecked R2 Standard rates on 17 December 2026. Verify the actual subscription and current usage before testing. The owner handles the account, terms and payment directly. Never put account identifiers, billing information, recovery codes, credentials or signed URLs in this record.

- [Account creation](https://developers.cloudflare.com/fundamentals/account/create-account/) is separate from [R2 subscription checkout](https://developers.cloudflare.com/r2/get-started/). Secure the login with [two-factor authentication](https://developers.cloudflare.com/fundamentals/user-profiles/2fa/) and protect the recovery codes.
- [R2 Standard](https://developers.cloudflare.com/r2/pricing/) includes 10 GB-months, one million Class A operations and ten million Class B operations monthly. Direct R2 egress is free. For one small synthetic image, a recovery copy and a few dozen requests, expect **USD 0 incremental usage** if the account's allowances are available. The allowance is shared, not a hard spending cap. Avoid Infrequent Access, add-ons and public delivery. Above the allowance, request charges are USD 4.50 and USD 0.36 per million for Class A and B respectively, with billing unit rounding. See [storage price changes](owner-setup.md).
- [Self-Serve Subscription Agreement](https://www.cloudflare.com/terms/) §§2.3–2.7 and 4 covers credentials, renewals, content rights, acceptable use and payment. Pay-as-you-go fees may apply beyond allowances. Cloudflare may temporarily authorize a card or reverse a nominal fraud check. Never approve unexpected paid items.
- [Developer Platform terms](https://www.cloudflare.com/service-specific-terms-developer-platform/#developer-platform-terms) explicitly cover R2. The published restrictions reviewed do not categorically exclude private storage of original, disclosed, non-explicit fictional adult creator media. This is a reading of the terms, not individual provider clearance. Require appropriate licenses, releases and privacy rights. Prohibit unlawful, infringing, exploitative, deceptive or harmful material, abuse of minors, disclosure of sensitive personal information and malware. Private objects are subject to the same obligations. Cloudflare can block content or suspend service and does not guarantee retention after termination. Maintain independent copies. Review destination and generation policies separately before use.

## Live evidence required

Guide the owner one action at a time. Use only a dedicated Standard test bucket, the default S3 endpoint and harmless generated test data. Leave the development database, existing owner and local media untouched. Use [bucket-specific Object Read & Write](https://developers.cloudflare.com/r2/api/tokens/) with a short lifetime. No account-admin or production token. Enter credentials privately for the run and revoke afterward.

| Check | Evidence and status |
| --- | --- |
| Billing | Owner reported zero billable usage before testing. Final invoice unverified. |
| Bucket isolation | Standard bucket verified empty before testing. Dashboard showed public access disabled, no custom domain and disabled public development URL. |
| Credentials | Temporary object read/write token scoped to the test bucket. No credentials installed in the app. |
| Upload and retrieval | Passed on live R2 through the application adapter. Generated PNG bytes and SHA-256 matched. |
| Authorization | Passed. R2 rejected missing authorization with HTTP 400 and an authorization-specific XML error. Signed GET returned 200 with the correct image. Altered signature returned 403. After 310 seconds the same five-minute link returned 403 while authenticated retrieval still worked. |
| Recovery | Passed. Verified deletion, restored the original key from a separate temporary copy and verified bytes, hash and unsigned denial again. Database and audit recovery tested separately in the local drill. |
| Cleanup | Test object removed and absence verified. Revoke the temporary user token. |
| Formal A4 acceptance | Pending owner decision after live evidence. No Railway deployment. |

## Isolated test procedure

The normal suite runs offline against local storage and a simulated R2 client. Six additional tests in `tests/test_r2_drill.py` simulate the validation procedure, including rejection of a nonempty or wrong bucket, failed expiration, corruption and uncertain writes. Simulated success does not establish live access.

Only after the account, costs, bucket privacy and token scope have been checked, use a private interactive terminal at the repository root. The live command is `uv run --locked python -m scripts.verify_r2`. It accepts no command arguments. The prompts hide the account ID and two S3 credentials. Enter them only at their respective prompts. Keep terminal recording disabled. The final RUN confirmation starts network requests. Credentials are used in memory for this process and never installed in the application.

The script checks the fixed test bucket is empty, then writes one small generated image under a random key through the existing R2 adapter. It checks the contents, fingerprint and signed access, waits 310 seconds for expiry and rechecks authenticated reads. It removes its own original, verifies absence, restores the same key from a temporary copy, verifies integrity and privacy and cleans up the test object. No production or development media is read. The local app remains unchanged.

After any interruption, review the test bucket before retrying. An unconfirmed write may leave an object. Do not delete anything that cannot be attributed to the test. Revoke test access after use. Record only safe outcomes and HTTP statuses.

## 17 December 2026 · First authenticated run

The owner reported zero billable usage before testing. Dashboard evidence confirmed Standard storage, public access disabled, no custom domain, public development URL disabled and a temporary bucket-specific Object Read & Write token. The live adapter confirmed an empty bucket, wrote the synthetic PNG, read matching bytes and SHA-256, removed the test object and verified absence. The direct HTTP probe could not reach R2 from the Cloud network. Signed access, expiry and restoration remain open. The corrected probe uses the configured proxy with TLS verification and refuses redirects. An unsigned probe of a nonexistent key returned the R2 missing authorization error. Repeat against an existing object before accepting the privacy check.

## Completed live rerun

The corrected proxy-aware test passed on 17 December 2026. All 61 automated tests also passed offline. The live run used the isolated adapter. The dashboard still uses local development storage. A5 remains on hold.
