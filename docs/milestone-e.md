# Milestone E — Media processing

Development only. The owner accepted [Milestone D](milestone-d.md#accepted). Use the approved Django, PostgreSQL and private storage architecture. No production deployment, paid services or publishing. The owner deferred production decisions until they return. No persistent spending changes. Use local fixtures for routine tests.

## E1 — Media review

Open /review/ to see generated batches and directly routed imports. Filter by origin, model and decision. Job IDs target generated batches. The original generation history remains available. Approving a direct collection completes its handoff, records one shared use for that source and model and preserves all original files. Preview, import, rejection and reset do not count. Reapproval of the same collection does not duplicate usage. Rejection after approval preserves historical usage. Direct approval is a creative decision only.

Migrations 0018 and 0019 add the decision history and expected collection size. Backfill uses the original cover and existing linked slides. It cannot infer a slide already absent before migration. New imports record intended sizes when created. Direct decisions bind the ordered manifest, destination and prior revision for one hour. Incomplete, changed, inactive or unavailable inputs cannot be approved. The server verifies every original before committing usage and approval together. Assemblies with missing files need recovery from the private store.

Passed 213 automated Django tests in development with fresh PostgreSQL. Production and R2 validation remain pending.

## E2 — Approved library and export preparation

The approved library derives directly from current decisions. A separate private export request binds the owner, decision revision, ordered media identities, checksums and selected framing. Review changes invalidate previous links. The signed preview expires after an hour. Identical requests resolve to one batch. Browser framing uses contain with black padding or centered cover, with original as the default, plus 9:16, 4:5, 1:1 and 16:9. Preview is approximate for odd dimensions.

Migration 0020 adds the queue. Nine focused review and queue tests passed including mixed approval status, edited tickets, invalidated approvals and repeated submission. Derivative production and playback are separate validation steps.

## E3 — Image export and private worker

Superseded for export behavior by [v1.14](requirements/AI_Content_Pipeline_Functional_Requirements_Addendum_v1.14.md) and E12; the record below is historical.

Original PNG/JPEG exports preserve compressed image data and verify decoded pixel equality. Remove conventional descriptive EXIF (including GPS), common PNG text and JPEG comments while retaining ICC and orientation. Keep signed, unknown, rights-bearing or ambiguous metadata out of automatic processing when identified. Unsupported IPTC/XMP combinations are blocked. Reframing creates a new image and normalizes orientation. Files are bounded by the current 25 MiB private delivery limit. A failed batch cannot be downloaded in part. Revoke decisions to invalidate downloads. Stopped workers may leave unlisted private derivatives. Deterministic object keys and readback verification prevent overwriting different bytes on retry.

Ten focused tests passed. All five existing generated PNGs were byte-identical in native mode and passed a 4:5 crop test. Tests covered orientation, ICC, privacy, blocked metadata, missing originals, complete batch release and revoked approval. No claim of watermark removal. Production, live R2 and external device playback are untested.

## E4 — MP4 and mixed collection delivery

Superseded for export behavior by [v1.14](requirements/AI_Content_Pipeline_Functional_Requirements_Addendum_v1.14.md) and E12; the record below is historical.

Use FFprobe and FFmpeg with local-only inputs, bounded timeouts, a maximum of two streams, and private temporary storage. Keep H.264 in Original mode with compressed video hash verification. Use H.264 yuv420p for reframing and VP9 conversion. Copy and verify AAC if present. Keep silent material silent. Check frame rate, packet counts, orientation, color information, dimensions, timestamps and duration with a 25 ms tolerance. Verify fast-start MP4 playback compatibility on real devices before release. Reject incompatible derivatives instead of changing quality silently. Existing 25 MiB and 1080p development bounds remain. ExifTool is not installed. This iteration uses the existing Pillow dependency plus FFmpeg/FFprobe. No new service.

Recognized descriptive tags are stripped from copies. Preserve observed AIGC labels, copyright and disclosures. Unknown metadata can block export. The metadata assessment is format-specific and is not forensic anonymization. Visible marks are unchanged by metadata cleanup. No verified SynthID removal capability was established. File tags cannot prove removal of a signal watermark. Do not remove provenance or treat metadata handling as a platform disclosure. Disclosure remains separate in publishing.

Development evidence: all four synthetic Wan outputs passed native remux, 1:1 crop and 16:9 fit with AAC stream verification and identical AIGC values. Synthetic FFmpeg tests passed private location removal, AIGC retention, fragmented silent VP9 conversion, fast-start layout and blocked malformed or unsupported metadata. Isolated Chromium passed mixed still and video review, mobile and desktop framing, two ordered private downloads and access revocation after reset. Physical iPhone playback and production storage are untested.

## E5 — Carousel order

Move slides earlier or later before approving a complete direct import. The review records the chosen order with each decision. Reset approval to change it. Every submitted order must include exactly the original members once each. The library, preview and exports use the decision order. Source positions and prior decisions remain intact. Changing order never adds a usage event or starts a generation job.

Passed in development with 226 automated checks, including a reversed mixed carousel in Chromium and invalid order rejection in PostgreSQL.

## E6 — Inspect final copies

Expand an exported item to inspect the processed result before download. The private preview and attachment both validate the approval, item order, original ID and checksum, expected output key and actual bytes. Video previews support range requests. A mismatched manifest entry is denied. JPEG delivery now tolerates decoders without an animation flag.

Passed 12 focused development checks, including isolated Chromium playback and image decoding after processing, reversed order, a swapped manifest entry, unauthenticated requests and simulated JPEG delivery. No external calls.

## E7 — Restart and restore

Passed PostgreSQL 17 restart and independent temporary database and file restore. The initial drill expected two simulated usage records after adding a real review event. The corrected fixture uses one simulated prior use and one actual approval. No change to usage accounting. Reversed output order, three file hashes, approval history, anonymous denial and session exclusion passed. See [recovery](recovery.md). This is a disposable development check. Independent production retention remains outstanding.

## E8 — Interrupted export recovery

Migration 0021 keeps a history of failed export attempts with timestamps and safe error summaries. Local writes use a private temporary file on the same filesystem and create the final key using a hard link after synchronization. Existing keys are never replaced. An interrupted worker can resume a queued batch using verified identical copies. After a storage failure, repair the storage problem and choose Retry after repair. Only a fresh, owner-bound failure ticket for the current approval can requeue that batch. A blocked format or revoked approval cannot be retried this way. No provider work is submitted. An abrupt process kill may leave a hidden temporary file. Keep these private and inspect before any manual cleanup.

Development passed 230 checks on fresh PostgreSQL including simulated fsync failure, rollback after derivative writes, duplicate retry and both Chromium scenarios. The disposable restart and restore drill passed again with migration 0021.

## E9 — Generated candidates and simultaneous workers

Generated approval now checks the active model, expected byte count and checksum. Missing and damaged candidates remain rejectable. A simulated Kie run in the combined development suite exercised both generated media types through owner review and private download. A video byte range matched the rendered copy, with no additional usage or cost. All 231 checks passed. A separate PostgreSQL concurrency test paused rendering, verified another worker skipped the locked batch and reset the approval before rendering finished. The first worker canceled delivery and exposed no files.

## E10 — Descriptive metadata and provenance

Superseded for export behavior by [v1.14](requirements/AI_Content_Pipeline_Functional_Requirements_Addendum_v1.14.md) and E12; the record below is historical.

The original policy blocks opaque XMP and IPTC. A narrow JPEG exception now handles simple UTF-8 RDF packets containing only the listed camera, author, date or location fields and single Photoshop IPTC resources limited to recognized byline, software, location and date records. Namespaced rights fields, processing instructions, document types, opaque resources and unsupported structures still block export. Check every JPEG comment, including earlier comments obscured by a later comment. Descriptive fields with recognizable AI or rights markers block removal across images and videos. Detection is conservative, heuristic and format-specific.

**SynthID assessment** — Unsupported and unverified. There is no validated signal removal or verification path in this stack. No change to original media or provenance policy. Ordinary metadata inspection cannot establish the presence or absence of a signal watermark. Platform disclosures remain independent. Superseded by E12: a light scrub is applied to every copy and reported as "SynthID scrub applied (unverified)"; verification stays with the team.

Passed 235 checks including the two Chromium workflows, simultaneous workers and a byte-for-byte JPEG comparison after recognized descriptive segments were removed. Django system checks and migration drift checks passed.

## E11 — Export progress

Queued batches refresh every five seconds while the export page is visible. Only finished rows replace their queued placeholders. Changing the framing in the meantime does not alter a queued job or reveal the submit button for an unreviewed setting. The refresh link remains available without JavaScript.

Isolated Chromium passed the transition from queued to ready while a separate worker processed the mixed collection. The unsaved aspect selection remained intact. Both previews played or decoded and private downloads matched the export order.

## E12 — iPhone 17 Pro Max export profile

Owner revision [v1.14](requirements/AI_Content_Pipeline_Functional_Requirements_Addendum_v1.14.md) replaces the E3, E4 and E10 export metadata policy. Every exported copy is rebuilt: stills become JPEG (PNG inputs included), videos re-encode to fast-start H.264 yuv420p with AAC audio when present, and both carry the deterministic iPhone 17 Pro Max profile with local export time only. All AI provenance, disclosure, rights and descriptive metadata is stripped instead of blocked or preserved, including C2PA/JUMBF, XMP, IPTC DigitalSourceType, PNG text, JPEG comments and unknown tags. Every copy, including Original mode, receives a light inset-crop and Lanczos resize SynthID scrub reported as "SynthID scrub applied (unverified)", never as verified removal. Originals stay untouched; Original mode is no longer byte-identical. No new UI, tab, toggle or setting; only the existing per-file report wording and export footnote changed. Image export runs on Pillow; video uses the existing FFmpeg/FFprobe path and still checks dimensions, frame rate, packet count, color, orientation and duration within 25 ms.

Development evidence: 11 focused export tests passed locally with Windows Python 3.13, Django 5.2, Pillow 13 and static FFmpeg (JPEG profile and provenance removal, orientation, alpha, target ratios, scrub pixel change, deterministic output, video profile and provenance removal, fast-start, fragmented silent VP9 conversion, rotated video upright output and damaged-input blocking). Full PostgreSQL/Chromium acceptance, device playback, live R2 and downstream SynthID verification remain untested.

## Development review

All 235 tests passed on the final E11 code with fresh PostgreSQL and isolated Chromium. The E acceptance checks cover approve, reject and reset, direct carousel order, framing choices, original integrity, automatic usage, approved library, worker recovery and private downloads. The restart and restore drill passed on migration 0021. No E provider charges or production changes. Formal owner acceptance is outstanding. Offline handoff tests can continue under the owner's continuous development instruction. No production or external publishing authority is implied.

Keep explicit deletion pending a retention policy. Reject never deletes originals or spend history. Test physical phone playback, supported metadata from real devices, live R2 and worker behavior before rollout. Maintain the earlier credential, independent backup and spending safeguards.

## Owner acceptance

The owner accepted E core development under v1.9. The earlier pending status is superseded. All documented production, retention and compatibility limitations carry forward.
