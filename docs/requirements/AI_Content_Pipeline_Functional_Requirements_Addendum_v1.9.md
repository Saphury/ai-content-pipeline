# AI Content Pipeline — Accelerated Operational MVP and Revised Development Priorities

Following supplementary research and strategic review in Thread 01 — Master Knowledge Base & Strategy and technical review in Thread 02 — Technical Infrastructure & Setup, I am revising our remaining development priorities.

Our objective is now to achieve a secure operational MVP as soon as possible, begin producing and publishing actual content, and improve the application through real operational experience.

Feature completeness and aesthetic refinement are no longer prerequisites for launch.

Preserve Functional Requirements v1.0 as the original baseline and create a new version-controlled functional requirements addendum documenting these revised priorities. These instructions supersede conflicting earlier release requirements.

## 1. Current Development Position

Our current understanding is:

- Milestones A–D are completed and accepted in development.
- Milestone E core functionality is completed.
- Milestones F1 and F2 are completed.
- Milestone F3 Caption Management is partially implemented.
- Production Railway deployment remains at A5.
- Consolidated live integration and production validation remain outstanding.

Reconcile this summary against the actual repository, development workspace and latest implementation state.

I accept Milestone E's completed core development functionality, with documented production validation and technical limitations carried forward.

Preserve completed functionality and existing GitHub checkpoints. Do not unnecessarily reopen accepted milestones.

## 2. Complete Current Caption Management

Finish F3 as currently scoped.

Do not expand caption management, introduce additional automation or redesign the publishing interface before launch.

Retain basic caption selection, editing and association with publishing records.

## 3. Resolve Gemini Video Analysis Restrictions

The current six-second and 1 MiB video analysis restrictions are insufficient for operational use.

Existing Milestone D documentation identifies these as conservative local development limits rather than verified Kie.ai provider limits.

Resolve this limitation as an immediate operational priority.

Requirements:

- Support complete visual and spoken audio analysis of source videos at least 15 seconds long.
- Support practical original source video file sizes of at least 25 MB where supported.
- Determine the actual Kie.ai Gemini endpoint input limits.
- Prefer direct analysis of original video files where practical.
- If necessary, generate a temporary compressed analysis copy.
- Preserve the original source file.
- Preserve the complete analysis duration and spoken audio.
- Do not silently trim clips, omit audio or analyze only a small portion of the source.
- Validate temporary copies for duration, playback, audio preservation and sufficient visual quality.
- Remove temporary analysis copies when no longer required.
- Preserve analysis caching, editable prompts, uncertainty handling and expenditure safeguards.

Retain Kie.ai Gemini as the preferred integration. Introduce another provider only if a demonstrated limitation makes it necessary and I approve the change.

Validate analysis using representative source videos containing speech, motion and scene details.

Do not introduce unnecessary additional subscriptions.

## 4. Generation Quality Validation

Retain Nano Banana Pro and Wan 3.0 as our primary image and video generation models.

Validate actual operational quality using the existing approved master reference images for our active models.

Previous synthetic provider trials established technical connectivity but did not establish satisfactory character consistency or real-world generation quality.

Validate:

- Correct reference image selection and delivery.
- Multiple master reference inputs where supported.
- Character consistency.
- Source-specific prompt generation.
- Image composition and visual quality.
- Video motion and temporal consistency.
- Audio behavior where applicable.
- Candidate previews, approval, processing and downloads.
- Estimated versus actual generation expenditure.

Use a small number of representative controlled jobs.

Do not introduce automated quality scoring or additional generation providers before launch.

Request approval before chargeable tests.

## 5. Production Soft Launch

Evaluate and prioritize a secure production soft launch before publishing integration is fully completed.

The intended soft-launch functionality is:

- Model management.
- Master reference image management.
- Content sourcing.
- Image generation.
- Video generation.
- LLM-assisted prompting.
- Content review.
- Media processing.
- Approved content library.
- Private downloads.

Publishing functionality may remain disabled until separately validated.

This should allow me to begin producing content and manually publishing it while the remaining Zernio integration is completed.

Use the existing production Railway project, PostgreSQL database, private Cloudflare R2 storage and private GitHub repository.

Do not create a separate temporary production architecture.

Implement or retain appropriate server-side feature controls so unvalidated functionality cannot perform live external operations.

Avoid duplicate deployment work. Use the same production environment and release process for the soft launch and subsequent publishing release.

## 6. Essential Production Readiness

Before enabling operational production use, complete the following:

### Security and infrastructure

- Rotate the previously exposed production database credential.
- Update dependent connections and verify that the old credential no longer works.
- Confirm production authentication and owner access protection.
- Configure production API credentials securely.
- Use appropriately restricted provider credentials.
- Keep all credentials outside GitHub, chat, browser-visible code and logs.

### Production deployment

- Review and apply outstanding production database migrations.
- Verify migration compatibility and rollback procedures.
- Deploy the current approved application to Railway.
- Validate the production build and required media-processing dependencies.
- Configure production background workers.
- Retain the existing PostgreSQL-backed job architecture.
- Avoid adding Redis, additional databases or unnecessary orchestration services.
- Confirm application independence from the Codex development workspace and my Windows PC.

### Private media storage

- Consolidate outstanding live R2 validation across model references, source media, carousels, generation outputs, processed exports and downloads.
- Verify media integrity, private access protection, video playback and authorized retrieval.
- Confirm that original files remain preserved.
- Address file-size and delivery restrictions that prevent representative operational use.
- Validate physical phone playback and export compatibility.

### Reliability and recovery

- Verify generation and processing worker restart behavior.
- Test recovery of interrupted and uncertain provider submissions.
- Prevent accidental duplicate paid requests.
- Reconcile provider job IDs, outputs, charges and local records.
- Establish independent encrypted production database and essential media backups.
- Verify isolated restoration and integrity.
- Preserve production deployment rollback procedures.

### Expenditure safeguards

- Verify application-wide and provider-specific spending controls.
- Confirm Railway resource monitoring and spending alerts.
- Ensure warning thresholds provide advance notice before any shutdown threshold.
- Estimate incremental production worker resource costs.
- Reconcile actual API expenditure and outstanding reservations.

Our existing infrastructure target remains approximately $20–25 per month, excluding publishing subscriptions and variable API usage.

If operational workers or additional storage materially increase this estimate, present the revised costs for approval.

### Production acceptance

Perform application-wide regression testing and representative end-to-end operational checks before enabling production use.

Use existing automated coverage wherever possible rather than requiring me to repeat every historical development acceptance test.

Present concise owner acceptance criteria focused on actual operational functionality.

## 7. Publishing Scope — Operational MVP

Retain basic publishing functionality across all three platforms through Zernio:

- Instagram.
- TikTok.
- Facebook.

Do not defer TikTok and Facebook entirely.

Reuse the existing Zernio integration and publishing architecture with platform-specific account, media and capability validation.

Use Zernio API v2 and verify current endpoint contracts.

Support:

- Single-photo publishing where supported.
- Ordered carousel or multi-image publishing where supported.
- Short-form video publishing.
- Instagram Stories.
- Exact manual date and time scheduling.
- Verified model-to-account mappings across all three platforms.
- Caption selection and editing.
- Basic scheduled-post list.
- Publication status synchronization.
- Cancellation and rescheduling where supported.
- Duplicate submission prevention.
- Failed, partial and uncertain publication recovery.
- Required platform disclosure controls.

Preserve explicit owner review and approval before live publication.

Recheck scheduled timestamps immediately before submission to prevent accidentally publishing a stale schedule immediately.

Retain per-destination provider IDs and publication outcomes.

Never blindly retry uncertain publication requests.

Use existing individual image generation and ordered carousel publishing. Dedicated carousel generation is not required.

Trial Reels should be supported where account eligibility permits, but Trial Reel validation must not block initial launch.

Validate actual platform limitations, including TikTok creator publishing requirements, AI-labeled photo post restrictions and any necessary draft-to-app completion workflow.

Do not claim direct publishing support for formats that cannot actually be published through the connected account.

Use manual publishing or provider-supported draft workflows as explicit fallbacks where necessary.

Defer:

- Recurring publishing queues.
- Automated scheduling optimization.
- Advanced calendar functionality.
- Additional scheduling enhancements.

Verify Zernio pricing for the actual account and workspace before connecting additional accounts. Current published pricing indicates two free connected accounts and $6 per additional account within the first ten connections.

Two models across Instagram, TikTok and Facebook would represent six connections and approximately $24 per month in Zernio charges.

Obtain my approval before activating additional paid connections.

## 8. Post-Launch Enhancement Backlog

Retain the following enhancements for future implementation:

### Generation

- Seedream 5.5 Edit as an alternative image generation model.
- Kling 3.0 and Motion Control as alternative video generation options.
- Concise descriptions explaining the strengths of available generation models.
- Dedicated carousel generation.
- Individual carousel slide regeneration.

### Quality Control

- Automated face consistency scoring.
- Automated outfit and unwanted-text quality checks.
- QC-assisted regeneration with expenditure controls.
- Optional video upscaling while preserving native frame rate.

### Publishing

- Scheduling inventory alerts.
- Recurring publishing queues.
- Advanced calendar functionality.
- Automated scheduling optimization.

### Research and Analytics

- Relative content outlier scoring using sufficiently representative samples.
- Winning Content & Variants.
- Advanced analytics.

### Additional Integrations and Automation

- Fanvue integration.
- Autonomous research agents.
- Autonomous production agents.
- Optional Telegram integration.

### User Experience

- Comprehensive UI/UX redesign.

The comprehensive UI/UX redesign is explicitly moved to the post-launch backlog.

Continue making necessary functional usability improvements, but do not undertake a full visual redesign before operational launch.

Do not implement these enhancements unless we explicitly determine that one is necessary to resolve an operational blocker.

## 9. Revised Development Sequence

Use the following proposed sequence:

1. Close Milestone E development acceptance and finish F3.
2. Resolve Gemini video analysis restrictions and prepare representative generation quality validation.
3. Complete essential production infrastructure, security, backup and deployment requirements.
4. Validate and release a secure production soft launch for content production and downloads.
5. Complete the remaining basic Zernio publishing integration for Instagram, TikTok and Facebook.
6. Perform final operational regression and representative end-to-end publishing validation.
7. Formally accept the operational MVP.
8. Begin post-launch enhancements based on actual operational experience.

Where practical, complete non-conflicting offline implementation work alongside production preparation.

Do not introduce parallel architectures, unnecessarily overlapping development branches or redundant deployment procedures.

## 10. Immediate Instructions

First reconcile these requirements against the actual latest implementation state.

Provide a concise response identifying:

- Remaining work necessary for the production soft launch.
- Remaining work necessary for three-platform publishing.
- Genuine technical blockers and dependencies.
- Expected additional recurring and variable expenditure.
- Any material conflicts with existing requirements.
- Decisions or external account actions requiring my involvement.

Update the functional requirements addendum, technical backlog and milestone documentation to reflect the revised operational MVP scope.

Then continue with completion of F3 and the next authorized development work.

Maintain the existing incremental testing, GitHub checkpoints, security safeguards, recovery procedures and cost controls.

Keep routine development moving without unnecessary approval requests for individual offline implementation details.

Obtain my approval before paid API tests, consequential production changes, additional subscriptions, account connections or live publication.

The priority is now to get the application into secure operational use as efficiently as possible, not to maximize the number of features implemented before launch.