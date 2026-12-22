# Owner guide · Accounts and costs

A4 is accepted and A5 commissioning is in progress. Follow the [hosting guide](a5.md) for the current production steps. No Windows development setup is required. The [A2 owner guide](a2.md) and [A4 validation record](r2-validation.md) describe separate development and test environments.

## Account security

Use accounts you control. Enable two-factor authentication on each service and keep recovery codes in a password manager. I will guide you through each provider's screens when we reach that step. Enter sensitive values directly in the protected settings. Never paste passwords, keys, recovery codes, database links or screenshots containing them into chat.

### 1. GitHub for private source code

The existing [private repository](https://github.com/Saphury/ai-content-pipeline) holds the application and its history. Keep access limited to the people and services that need it. [GitHub Free includes private repositories](https://github.com/pricing). No personal access token needs to be shared.

### 2. Cloudflare for private files

R2 is active. Keep the production Standard bucket private with the public development URL disabled and no custom domain. Use a separate Account API token with **Object Read & Write** for the production bucket alone. Save both S3 keys in a password manager when displayed. For rotation, add the replacement to Railway, deploy and verify private upload and retrieval before revoking the old credential. The A4 test token was revoked.

[Bucket privacy](https://developers.cloudflare.com/r2/buckets/public-buckets/) · [Scoped credentials](https://developers.cloudflare.com/r2/api/tokens/)

### 3. Railway for hosting and the database

Railway Pro was approved for A5. The owner saved a $20 resource alert. Pause for review if projected monthly infrastructure exceeds $25. Keep the PostgreSQL service private and GitHub automatic deployment disabled. Check the reviewed revision and [service settings](a5.md#railway-web-service-settings) before each release.

Railway should supply the database connection internally. Store these values only in protected service variables.

| Setting | Source |
| --- | --- |
| `DATABASE_URL` | Reference to Railway PostgreSQL's private connection |
| `DJANGO_SECRET_KEY` | Randomly generated separately for each environment |
| `R2_ACCESS_KEY_ID`, `R2_SECRET_ACCESS_KEY` | Restricted R2 credential |
| `R2_ENDPOINT_URL`, `R2_BUCKET_NAME` | Private production bucket and account endpoint without bucket path |
| `PIPELINE_ENV`, `MEDIA_BACKEND` | `production` and `r2` |
| `RAILWAY_PUBLIC_DOMAIN`, `PORT` | Railway provides these for the web service |

Create the app owner through a private administrative session. Use a unique password stored in your password manager. A public sign-up page, email subscription and custom domain are unnecessary for A. See the [private password recovery procedure](../README.md).

[Database setup](https://docs.railway.com/databases/postgresql) · [Pre-deploy migrations](https://docs.railway.com/deployments/pre-deploy-command) · [Deployment controls](https://docs.railway.com/deployments/github-autodeploys)

## Budget check

Prices below are in USD, checked on December 15, 2026. Recheck at checkout. The infrastructure target is **$20–25 per month**. It does not authorize spending.

| Item | Planning estimate |
| --- | --- |
| Local demonstration and private GitHub Free repository | $0 in new provider charges |
| [Railway](https://docs.railway.com/pricing/plans) | Hobby starts at $5 for personal projects. Budget for Pro at $20 for production. Each minimum includes the same dollar amount of resource usage. Excess usage is billed. |
| [R2 Standard](https://developers.cloudflare.com/r2/pricing/) | $0 within the monthly allowance of 10 GB-months, 1 million Class A operations and 10 million Class B operations. Storage and operations above those allowances are metered. Direct R2 egress is free. |

**Illustration only.** If the web app and database together average 1 GB memory and 0.1 CPU core for a month, with 5 GB of volume storage and 10 GB outbound traffic, Railway resource charges would be about $13.25. On Pro the bill would be $20 before taxes and extras. At 2 GB average memory the same example would reach $23.25. Extra environments, backup storage, media transfers and future workers can take the total above $25.

Railway's [compute hard limit](https://docs.railway.com/pricing/cost-control) can take the app and database offline. Review that trade-off before enabling it. It does not cap Cloudflare or provider bills. R2 has announced a Standard storage rate change from $0.015 to $0.0185 per GB-month above the allowance for new subscriptions from January 1, 2027 and existing pay-as-you-go subscriptions from March 15, 2027.

Before using real media, agree on database backup frequency, retention, separate protected copies of essential files and deletion rules. Measure actual test usage before committing to ongoing hosting.

## Accounts that can wait

Apify can wait until C. Start with manual imports and check free allowance and actor fees first. No generation account or credits are needed before D. Verify Nano Banana Pro and Wan 3.0 providers then. Google AI Pro does not establish API entitlement. The owner already has a funded Kie.ai account. Prefer Kie.ai for both, including assessment of Wan 3.0 Prime. See [owner decisions](decisions.md). Upload-Post and authorized social connections wait until F. No Kling, Google Drive, analytics or separate assistant subscription is required for the Foundation.
