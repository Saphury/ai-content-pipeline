# AI Content Pipeline — Functional Requirements Addendum v1.1

**Date:** December 18, 2026  
**Status:** Approved for development backlog  
**Baseline:** Functional Requirements v1.0

This addendum supplements Functional Requirements v1.0 and the previously approved technical clarifications. It does not replace the original requirements, change the approved architecture or alter the milestone sequence.

## 1. LLM-Assisted Prompt Generation — Milestone D

Introduce integrated LLM-assisted source analysis and prompt generation.

### Prompting modes

- Manual prompting.
- Saved, reusable prompt templates.
- AI-assisted prompt generation.

### Functional requirements

- Analyze source photos and videos.
- Generate optimized, editable prompts for Nano Banana Pro and Wan 3.0.
- Incorporate the selected model's stored master reference images.
- Support user-requested creative changes, including clothing, setting, composition and other visual characteristics.
- Store source analysis separately from the final generation prompt.
- Allow users to review and edit generated prompts before submitting generation jobs.
- Retain source analysis, template versions, reference associations, final prompts, provider information and expenditure records.
- Cache completed source analysis using existing file fingerprints, analysis configuration and relevant template versions.
- Reuse valid cached analysis across different model profiles and creative variations.
- Prevent unnecessary repeated chargeable analysis requests.
- Allow authorized lifestyle content that does not require modification to bypass AI analysis and generation and proceed directly to media processing.

### Provider selection

Kie.ai remains the preferred unified provider for:

- Nano Banana Pro — image generation.
- Wan 3.0 — video generation.
- Gemini — source analysis and prompt development.

Evaluate Gemini through Kie.ai first to consolidate billing, credentials and integrations.

During Milestone D, validate actual endpoint functionality, supported inputs, video duration limits, audio comprehension, response quality, pricing and reliability.

Consider direct Google Gemini API integration only if a demonstrated limitation justifies introducing another provider.

Do not commit to a specific Gemini version until testing is performed.

## 2. Prompt Development References — Milestone D

Two supplementary prompt references have been identified:

- `gemini-video-recreation-prompt.txt`
- `ai-model-video-restyle-prompt.txt`

These files will be supplied when Milestone D begins. They are supplementary development references, not authoritative functional requirements.

Use them as inspiration for developing our own optimized, provider-specific prompt templates.

### Recreation workflow

The generation provider receives a written prompt and the selected model's master reference images. It does not necessarily receive the original source video.

The generated prompt should therefore be self-contained and describe the relevant scene, actions, clothing, environment, camera behavior, lighting, audio and requested creative changes.

### Reference-based editing workflow

The generation provider receives authorized source media alongside character references and editing instructions.

The prompt should focus on requested modifications and supported source characteristics, subject to actual provider capabilities.

### Initial template categories

- Nano Banana Pro image recreation.
- Nano Banana Pro image editing.
- Wan video recreation.
- Wan reference-based video editing.
- User-defined custom templates.

Incorporate uncertainty handling, timestamped analysis where appropriate, audio analysis, creative controls and potential generation artifact warnings.

Do not assume exact motion preservation, lip synchronization or timestamp precision without validating provider functionality.

## 3. Automated Media Processing — Milestone E

Implement automated, format-aware metadata privacy cleanup as a standard background operation for exported images and videos.

### Descriptive metadata cleanup

Remove nonessential embedded descriptive metadata wherever technically supported and appropriate, including:

- GPS and location information.
- Device identifiers and serial numbers.
- Camera make and model information.
- Personal and author information.
- Editing software information and history.
- Embedded creation and modification timestamps.
- Embedded thumbnails.
- Copyright and rights metadata where authorized.
- Other nonessential EXIF, IPTC, XMP and descriptive metadata fields.

Handle AI provenance separately from ordinary descriptive metadata cleanup.

Copyright, authenticity and disclosure decisions are managed separately by the business owner and legal team.

### Essential technical properties

Preserve or appropriately normalize:

- Resolution.
- Aspect ratio.
- Native frame rate.
- Codec and container information.
- Color profiles and color space.
- Orientation.
- Audio and video synchronization.
- Other essential display and playback information.

### Processing requirements

- Preserve original source and generated media files.
- Apply processing to separate exported copies.
- Retain native image and video quality by default.
- Prefer lossless metadata and container operations where supported.
- Avoid unnecessary re-encoding and quality degradation.
- Verify output properties and file integrity after processing.
- Maintain associations between original media, processed exports and audit records.
- Record processing status and errors.
- Automate routine processing without requiring manual intervention.

Evaluate ExifTool, FFmpeg, FFprobe and the existing Pillow dependency during Milestone E.

### Explicit exclusions

- Do not implement fingerprint randomization.
- Do not fabricate camera or device metadata.
- Defer Topaz upscaling.
- Defer 60 FPS interpolation.

Metadata cleanup remains separate from embedded visual watermarks and platform-level disclosures.

## 4. Future Enhancements — Deferred

Record the following as potential post-MVP enhancements:

- Autonomous content research agents.
- Agent-assisted generation and production queues.
- Further automation of the end-to-end content workflow.

Do not implement autonomous agents during the current MVP.

## 5. Dependencies on Milestones B and C

Milestone B should establish model profiles and master reference image associations that can be consumed by the future generation and LLM-assisted prompting workflows.

Milestone C should establish source media records and file associations that can be consumed by the future source analysis and generation workflows.

Do not prematurely implement Milestone D functionality or unnecessarily expand Milestones B and C.

## 6. Architecture and Development Constraints

Preserve the existing approved architecture:

- Django.
- PostgreSQL.
- Railway Pro.
- Cloudflare R2.
- Private GitHub repository.
- PostgreSQL-backed background processing.

Maintain all previously approved security safeguards, cost controls, duplicate submission prevention, human approval, publishing validation, environment separation and recovery requirements.

No additional infrastructure, subscriptions or paid API integrations are authorized by this addendum.

## 7. Documentation and Implementation Instructions

Please:

- Save this addendum under `docs/requirements/AI_Content_Pipeline_Functional_Requirements_Addendum_v1.1.md`.
- Preserve Functional Requirements v1.0 unchanged.
- Update the relevant development backlog and milestone documentation.
- Record technical dependencies requiring validation during Milestones D and E.
- Preserve all existing GitHub checkpoints.
- Identify any material conflicts with the original requirements.

Continue Milestone B as already authorized. Implement these additional requirements only when their respective milestones begin.

Do not interrupt the current development sequence or reopen completed Foundation work.
