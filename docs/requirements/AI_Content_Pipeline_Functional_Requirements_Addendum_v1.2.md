# AI Content Pipeline — Functional Requirements Addendum v1.2

Owner-approved revision during B3 review. Read with [v1.0](AI_Content_Pipeline_Functional_Requirements_v1.0.md) and [v1.1](AI_Content_Pipeline_Functional_Requirements_Addendum_v1.1.md). This revision takes precedence over conflicting Phase 00 and Phase 02 requirements, the D milestone table, suggested prompt entities and v1.1 sections 1–2. All unrelated requirements and the development sequence remain unchanged.

## B — Model Management

Manage profiles, versioned master images in six standard categories plus additional owner-named categories, preferred reference categories and social account mappings through Zernio. Remove standalone prompt libraries, reusable prompt templates (shared, custom or model-specific) and default prompts throughout the application. Each source and creative request generally needs its own prompt. Keep historical data and audit events. Move caption creation and management to Phase 04 publishing.

## D — Content Generation

Provide separate image and video workspaces. Select source media and a model. Automatically retrieve that model's master references, show preferred categories, allow review and selection, and record exact versions used.

Accept optional creative instructions. Offer manual prompting or LLM source analysis and dynamic, editable prompt generation for each job. Preserve human review before submission. Save the final prompt with its individual generation record alongside settings, references, provider and costs.

Keep source analysis separate. Cache it by file fingerprint, relevant analysis configuration and internal analysis instruction revision. Reuse valid analysis across model and creative variations. Prevent duplicate paid analysis. Preserve authorized bypass.

Use the two supplementary files identified in v1.1 to inform internal provider-specific instructions for recreation and editing. No user-facing template controls. Retain the provider evaluation and validation requirements of v1.1.

## F — Publishing

Create, manage and review captions here. Keep the final caption with publishing history. Continue to verify account ownership and destination before publishing.

No new spending, integrations or infrastructure are authorized.
