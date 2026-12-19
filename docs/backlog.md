# Technical backlog

## Foundation follow-up

A5 accepted with [open limitations](a5.md#owner-review). Before sensitive or valuable production content, rotate the exposed database credential and verify dependent connections. Establish independent encrypted database and original media retention with a verified restore and manifest per the [recovery procedure](recovery.md). Do not include secrets or private assets in Git.

Check scheduled snapshot completion, isolated volume and production media recovery, session timing and edge header handling. Confirm actual invoices, email delivery and an alert below the hard stop. Monitor Railway and R2 separately and pause if projected overhead exceeds $25. Retain [temporary media limits](decisions.md#temporary-foundation-limits) including manual cleanup until their respective reviews.

## Approved addendum dependencies

Owner revision [v1.2](requirements/AI_Content_Pipeline_Functional_Requirements_Addendum_v1.2.md) replaces earlier prompt library requirements and moves captions to publishing. Preserve AI provenance and disclosures during E. Only remove rights fields with authorization. Escalate ambiguous or signed metadata before transformation.

- B and C supply stable versioned model references and authorized source files with fingerprints respectively. Keep reusable source analysis separate from character-specific prompts.
- D validates Gemini through Kie.ai first, Nano Banana Pro and Wan 3.0 input constraints, durations, audio, output quality, reliability and cost. No Gemini version chosen. Check analysis cache scope, fingerprints, configuration and internal analysis instruction revisions, charge deduplication, manual edits, human approval, source bypass and both recreation and reference editing. Use both supplementary files for internal instructions. Provide separate image and video workspaces, manual or dynamic prompts and per-job final text.
- E evaluates ExifTool, FFmpeg, FFprobe and Pillow on export copies. Verify privacy removal, original integrity, fidelity, timing, color, orientation, audio sync, provenance and audited failures. No fingerprint randomization or invented metadata.
- Later only: Topaz, frame interpolation, research agents, agent-assisted queues and wider automation. No new purchases authorized.

## Deferred work from [addendum v1.3](requirements/AI_Content_Pipeline_Functional_Requirements_Addendum_v1.3.md)

- **E · Export privacy.** Test descriptive EXIF, IPTC and XMP cleanup separately from signal watermarks, visible marks and platform disclosures. Preserve originals, quality, technical properties and audit links.
- **E · SynthID removal request.** Assess authorization, provenance requirements, feasibility, quality and verification separately. Metadata cleanup alone never counts as watermark removal.
- **G · UI/UX redesign.** After core functionality, complete the cross-module desktop and mobile redesign before final regression and release. Keep presentation modular during ongoing development. See the [milestone plan](milestones-e-g.md).

[Addendum v1.4](requirements/AI_Content_Pipeline_Functional_Requirements_Addendum_v1.4.md) applies across future workflows. Legal tracking stays external. Retain optional source links only.

D and E must implement [success-only source usage](requirements/AI_Content_Pipeline_Functional_Requirements_Addendum_v1.5.md) with independent duplicate job prevention.

- C5e — Verify [individual Story targeting](requirements/AI_Content_Pipeline_Functional_Requirements_Addendum_v1.6.md) and per-item costs before enabling live Story links. Keep profile searches separate.
