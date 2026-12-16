# A4 · Live Cloudflare R2 validation

**Open.** The owner approved all A4 Cloud Desktop development tests. Cloudflare account creation and verification were reported by the owner. No R2 result can be inferred from the [offline tests](a4.md). A5 stays on hold until all live checks pass and the owner formally accepts A4.

## Billing and policy review

Reviewed Cloudflare's published terms and rates on 16 December 2026. Check the actual account and checkout terms again before activation. The owner handles the account, terms and payment directly. Never put account identifiers, billing information, recovery codes, credentials or signed URLs in this record.

- [Account creation](https://developers.cloudflare.com/fundamentals/account/create-account/) is separate from [R2 subscription checkout](https://developers.cloudflare.com/r2/get-started/). Secure the login with [two-factor authentication](https://developers.cloudflare.com/fundamentals/user-profiles/2fa/) and protect the recovery codes.
- [R2 Standard](https://developers.cloudflare.com/r2/pricing/) includes 10 GB-months, one million Class A operations and ten million Class B operations monthly. Direct R2 egress is free. For one small synthetic image, a recovery copy and a few dozen requests, expect **USD 0 incremental usage** if the account's allowances are available. The allowance is shared, not a hard spending cap. Avoid Infrequent Access, add-ons and public delivery. Above the allowance, request charges are USD 4.50 and USD 0.36 per million for Class A and B respectively, with billing unit rounding. See [storage price changes](owner-setup.md).
- [Self-Serve Subscription Agreement](https://www.cloudflare.com/terms/) §§2.3–2.7 and 4 covers credentials, renewals, content rights, acceptable use and payment. Pay-as-you-go fees may apply beyond allowances. Cloudflare may temporarily authorize a card or reverse a nominal fraud check. Never approve unexpected paid items.
- [Developer Platform terms](https://www.cloudflare.com/service-specific-terms-developer-platform/#developer-platform-terms) explicitly cover R2. The published restrictions reviewed do not categorically exclude private storage of original, disclosed, non-explicit fictional adult creator media. This is a reading of the terms, not individual provider clearance. Require appropriate licenses, releases and privacy rights. Prohibit unlawful, infringing, exploitative, deceptive or harmful material, abuse of minors, disclosure of sensitive personal information and malware. Private objects are subject to the same obligations. Cloudflare can block content or suspend service and does not guarantee retention after termination. Maintain independent copies. Review destination and generation policies separately before use.

## Live evidence required

Guide the owner one action at a time. Use only a dedicated Standard test bucket, the default S3 endpoint and harmless generated test data. Leave the development database, existing owner and local media untouched. Use [bucket-specific Object Read & Write](https://developers.cloudflare.com/r2/api/tokens/) with a short lifetime. No account-admin or production token. Enter credentials privately for the run and revoke afterward.

| Check | Evidence and status |
| --- | --- |
| Billing | Pending owner review of plan, included usage, recurring fees and checkout before activation. |
| Bucket isolation | Pending. Confirm [public development URL and custom domains](https://developers.cloudflare.com/r2/buckets/public-buckets/) disabled. No public routes or policies. A denied S3 request alone cannot prove other endpoints are disabled. |
| Credentials | Pending. Confirm access limited to objects in this test bucket. Keep keys out of chat, Git, command arguments and logs. |
| Upload and retrieval | Untested. Compare byte counts and SHA-256 after an authenticated upload and download through the adapter. |
| Authorization | Untested live. Require denial without authorization and for a modified signature. Verify a [signed GET](https://developers.cloudflare.com/r2/api/s3/presigned-urls/) returns the exact image before expiry, fails after five minutes and leaves authenticated reads working. |
| Recovery | Untested live. Restore the test original from a separate protected copy and recheck content and privacy. The [combined PostgreSQL and local recovery drill](recovery.md) covers persistence of ownership and audit history separately. |
| Cleanup | Pending. Remove only the test objects created during the run, verify absence and revoke the temporary token. Record any residual resources and owner decision. |
| Formal A4 acceptance | Pending owner decision after live evidence. No Railway deployment. |
