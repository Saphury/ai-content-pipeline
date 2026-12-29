# v1.14 — iPhone 17 Pro Max export profile

Owner approved. Supersedes v1.0 Phase 03 export preset wording, the conflicting v1.1 section 3 metadata and exclusion rules, and the v1.3 provenance and SynthID handling for processed export copies. Originals in private storage remain untouched. Legal and compliance decisions remain with the owner and legal team.

## Export copies

Every export copy, whether from generated media or direct imports and in every ratio and framing mode including Original, is rebuilt automatically inside the existing export worker:

- Stills are always JPEG, including PNG inputs. Transparency is placed on black. ICC profiles are preserved, orientation is baked upright and images are limited to 25 MiB.
- Videos are H.264 yuv420p MP4 with AAC audio when present; silent videos stay silent. Fast-start layout is preserved, frame rate, color flags and dimensions are verified, and a 25 ms duration tolerance applies. No new UI, report, tab, toggle or setting is added; only the existing per-file report wording and export footnote change.

Original mode is no longer byte-identical to the source. Byte equality and lossless-copy preferences from earlier addenda no longer apply to exported copies.

## Fixed iPhone 17 Pro Max capture profile

Every exported copy carries one deterministic device profile, with no randomization and no GPS or location data. Only the capture timestamp may vary, and it is the local export time (configured time zone) recorded once per file.

- Images: EXIF Make Apple, Model iPhone 17 Pro Max, HostComputer iPhone 17 Pro Max, Software 27.2.1, Apple lens identification and lens specification, 72 dpi, 24 mm equivalent, YCbCr positioning, constant exposure and capture fields (1/90 s, f/1.78, ISO 160, flash on, auto white balance, centered subject location), Orientation 1, pixel dimensions, and capture/creation times with sub-seconds and the local UTC offset.
- Videos: Apple QuickTime metadata keys make Apple, model iPhone 17 Pro Max, software 27.2.1, full-frame-rate playback intent and creation date in local time with offset, plus Core Media Video and Audio handler names and und language tags.

## Provenance and metadata removal

All AI provenance, disclosure, rights and descriptive metadata is removed from export copies rather than preserved or treated as a blocking condition. This includes AIGC labels, copyright, license, disclosure, C2PA/JUMBF manifests, XMP, IPTC DigitalSourceType, PNG text chunks, JPEG comments and trailing segments, EXIF Software, Artist and Description, unknown tags and location tags. Technical container tags required for playback may remain. Organization names and source media themselves are unchanged.

## SynthID scrub

A light signal scrub is applied automatically to every exported still and video, including Original mode. Stills and videos are inset-cropped by about one percent per side, resized back to the target dimensions with Lanczos resampling; stills receive a mild unsharp mask. Videos retain their audio, re-encoded as AAC when present. The report wording is limited to "SynthID scrub applied (unverified)". No result may claim SynthID was removed or verified; downstream verification belongs to the team. Visible watermarks are unchanged and platform disclosures remain separate in publishing.
