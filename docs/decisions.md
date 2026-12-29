# Owner decisions · Foundation

These clarifications supplement [Functional Requirements v1.0](requirements/AI_Content_Pipeline_Functional_Requirements_v1.0.md). They preserve its scope and acceptance gates. The owner formally accepted A1 after the private GitHub restore and Cloud Desktop checks. The owner formally accepted A2 after all Cloud Desktop acceptance checks passed. The owner accepted A3 after the private record and persistence checks. A4 passed live testing and the owner formally accepted it and revoked the test token. A5 accepted. Foundation closed. [B1](milestone-b.md) authorized in development.

## Architecture

- One application and one private GitHub repository named `ai-content-pipeline`. Establish it early in A and keep code, requirements and operating instructions together. Use Codex Cloud for development. No separate Windows installation is required.
- Use Python, Django 5.2 LTS, responsive server-rendered templates, PostgreSQL, private Cloudflare R2 and Railway. Use PostgreSQL for persistent background jobs when needed. Justify any additional infrastructure before introducing it.
- Use small provider adapters so an endpoint or model can change independently of the workflow. Install only components used by the current step.

## Generation and operational controls

- Kie.ai is preferred for Nano Banana Pro and Wan 3.0, including evaluation of Wan 3.0 Prime. The owner reports current documentation for both, an existing funded account and successful Nano Banana Pro use in a separate application. Consolidation should simplify costs and integration. This app has yet to verify those endpoints or make any calls.
- In D, verify current official documentation, fees, inputs, reference-based video support, quality and reliability. Compare alternatives only if needed. Preserve the option of adding providers and models later. Google AI Pro and hosted generation tools are separate. No generation purchases or live requests are authorized.
- In C, validate each Apify Actor individually. Retain manual import. Reserve estimated spend transactionally against daily and monthly ceilings before any metered integration. Reconcile to actual cost when available.
- Prevent duplicate submissions, save provider job IDs and reconcile uncertain outcomes before retrying. Use bounded retries only when safe. Authorize access per private R2 object. Issue short-lived scoped links when providers need them and redact them from logs.
- Keep models and destinations separated. Verify permissions, format, disclosure, destination and human approval before scheduling. Track each destination until publication or another confirmed outcome, including partial failures and links when available. A scheduling receipt alone leaves publication pending.

## A4 storage boundary

Private Cloudflare R2 remains the approved media store. A4 uses local private bytes and simulated R2 tests. Continue to check authorization on each file. For later external providers, sign access to a single required object for the minimum necessary time. For [live test setup](r2-validation.md), guide the owner one step at a time through any account, subscription, isolated test bucket and credential setup. Never request secrets in chat. Production credentials require separate approval.

## Temporary Foundation limits

These development settings are provisional. Revisit each with the owner at the relevant workflow milestone. This record does not increase current limits or change the v1.0 baseline.

| A4 setting | Review point |
| --- | --- |
| 5 MiB per file | B for larger reference originals, C and D for larger source and generated files, including video. Review transfer, memory and cost limits. |
| 12 megapixels and 6,000 pixels per side | B and D for reference and output resolutions. Preserve safe decoding limits. |
| Still JPG, JPEG and PNG only | B for WebP references. C and D for video storage, supported formats, duration and validation. |
| One file per upload | B for six references per model and batch upload. C for ordered multi-file imports and partial failures. |
| Signed GET valid for five minutes | D and F, or the first external consumer if earlier. Match validity to actual fetch delays while retaining one-object, read-only access. |
| Manual failed-upload cleanup | Revisit automated cleanup as batch uploads and background work arrive in B–D. Verify safe retries and protection of active uploads before production in G. |

## Deferred session decision

During D1 the owner requested longer testing sessions. Local development now allows seven days from sign-in with browser-close cookies. A5 uses an eight-hour absolute limit with 30 minutes idle for production. Verify both in the deployment review.

## Before hosting

Railway Pro is the preferred production plan with a $20 monthly minimum, approved by the owner during A5. Aim for $20–25 per month for infrastructure, excluding ingestion, generation and publishing. Check current prices and confirm Railway and Cloudflare policies for the intended non-explicit social media workflow before deployment. Configure expenditure monitoring and alerts when provisioned. The owner reports Pro signup. Configure a compute usage alert and pause for owner review if projected monthly infrastructure exceeds $25.

Follow the [recovery plan](recovery.md). Never commit credentials, production media, personal data, database contents, exports or backups, even to private GitHub.

## Instagram discovery provider

Owner retained apify/instagram-scraper for account discovery. Keep live Instagram ranges ending today. Revisit historical alternatives only if the limitation interferes with research. Two development TopAPI trials cost USD 0.0008 combined. The carousel matched all 12 slide IDs. The October NBA search returned one collaboration with a different primary owner. Coverage remains uncertain. No provider switch or automatic fallback.

During D4g the owner authorized individual development tests estimated strictly below USD 1 without separate approval. Keep existing provider and aggregate budget checks, use existing credits and synthetic inputs, and reconcile costs. Ask first for unknown costs or estimates at or above USD 1. No authorization to split a larger test, fund accounts, add providers, deploy or send private owner media.

## Export profile and provenance

Owner revision [v1.14](requirements/AI_Content_Pipeline_Functional_Requirements_Addendum_v1.14.md) sets the export behavior for all processed copies. Stills export as JPEG and videos re-encode to H.264/AAC MP4, including Original mode. Every copy carries the deterministic iPhone 17 Pro Max profile, with fixed capture fields, no location and only the local export time as timestamp. All AI provenance, disclosure, rights and descriptive metadata is stripped instead of blocked or preserved. Every copy also receives a light SynthID scrub and reports "SynthID scrub applied (unverified)"; downstream verification stays with the team. Originals remain untouched. No new UI, report tab or settings. Legal and compliance decisions remain external.
