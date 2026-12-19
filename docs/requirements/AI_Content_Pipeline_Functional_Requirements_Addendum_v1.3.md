# AI Content Pipeline — Functional Requirements Addendum v1.3

Backlog only. Read alongside [v1.0](AI_Content_Pipeline_Functional_Requirements_v1.0.md), [v1.1](AI_Content_Pipeline_Functional_Requirements_Addendum_v1.1.md) and [v1.2](AI_Content_Pipeline_Functional_Requirements_Addendum_v1.2.md). The existing architecture, milestone order and acceptance process remain in effect.

## Milestone E — Media processing

Keep four distinct categories in requirements, testing and user-facing reports.

| Category | Treatment |
|---|---|
| Conventional embedded metadata | Automatically clean nonessential descriptive EXIF, IPTC and XMP fields on exported copies where supported. Preserve technical fields, provenance and disclosures. Remove rights fields only where authorized. |
| Embedded digital watermarks | Google SynthID is encoded in the media signal itself. Track the owner's SynthID removal request as a separate operation in the export phase. Ordinary metadata cleanup cannot establish that SynthID was removed. |
| Visible watermarks | Marks rendered in the picture or video frames are outside descriptive metadata cleanup. No visible watermark removal is requested. |
| Platform disclosures | Publishing labels and platform settings are managed independently in the publishing workflow. File processing cannot satisfy or cancel disclosure obligations. |

The SynthID request raises a potential conflict with the existing AI provenance safeguards. During E, review the applicable rights, provider terms, disclosure obligations, technical feasibility, independent verification and impact on native quality. Record the decision separately. Preserve provenance by default. If removal is unsupported, unauthorized or unverifiable, report that status and never claim success based on metadata inspection.

Retain all v1.1 section 3 requirements. Keep source and generated originals intact. Prefer lossless processing and avoid unnecessary re-encoding. Verify resolution, aspect ratio, orientation, color profiles and space, frame rate, codec and container, audio synchronization, integrity and playback. Retain original-to-export associations, audit history, processing status and errors.

## UI/UX redesign — After core MVP functionality

Schedule a dedicated redesign within Milestone G after core workflows are functional and before final application-wide regression testing and MVP release. Continue incremental tests throughout development.

Until then, prioritize functionality, usability and maintainability. Keep reusable components, Django templates and styles modular. Keep business logic, database structures and provider integrations independent of presentation so layout changes can reuse existing functionality.

Cover the visual direction, palette, typography, dashboard, navigation and sidebar organization, component placement and styling, functional workspace layouts, workflow clarity and efficiency. Refine desktop and mobile layouts across all modules. Review representative tasks on both screen sizes for consistency, clarity and unnecessary steps before final regression.
