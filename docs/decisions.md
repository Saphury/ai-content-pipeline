# Owner decisions · Foundation

These clarifications supplement [Functional Requirements v1.0](requirements/AI_Content_Pipeline_Functional_Requirements_v1.0.md). They preserve its scope and acceptance gates. The owner formally accepted A1 after the private GitHub restore and Cloud Desktop checks. The owner formally accepted A2 after all Cloud Desktop acceptance checks passed. The owner accepted A3 after the private record and persistence checks. A4 and continued private GitHub checkpoints are authorized. Stop at A4 for owner review. No paid infrastructure, new subscriptions or live production integrations are authorized.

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

Private Cloudflare R2 remains the approved media store. A4 uses local private bytes and simulated R2 tests. Continue to check authorization on each file. For later external providers, sign access to a single required object for the minimum necessary time. When live setup is authorized, guide the owner one step at a time through any account, subscription, isolated test bucket and credential setup. Never request secrets in chat. Production credentials require separate approval.

## Deferred session decision

Keep the current fixed 30 minutes from sign-in throughout development pending review. Before production deployment, evaluate an eight-hour maximum with a separate inactivity timeout for extended content production. Decide the idle period with the owner after considering unattended sessions and work in progress. Test both limits, sign-out and reauthentication before rollout. No change has been approved yet.

## Before hosting

Railway Pro is the preferred production plan with a $20 monthly minimum, subject to final A5 approval. Aim for $20–25 per month for infrastructure, excluding ingestion, generation and publishing. Check current prices and confirm Railway and Cloudflare policies for the intended non-explicit social media workflow before deployment. Configure expenditure monitoring and alerts when provisioned. No paid provisioning, live credential connection or deployment is authorized in A4.

Follow the [recovery plan](recovery.md). Never commit credentials, production media, personal data, database contents, exports or backups, even to private GitHub.
