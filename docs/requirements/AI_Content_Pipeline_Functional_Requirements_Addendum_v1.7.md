# C5 — Content Sourcing functional clarifications

Approved by the owner. This revision supersedes conflicting C5 decisions, including older planner limits and workflow assumptions. Preserve v1.0 unchanged and retain [individual Story scope](AI_Content_Pipeline_Functional_Requirements_Addendum_v1.6.md).

## Providers and individual URLs

Compare Apify actors for reliability, recurring cost, completeness, accuracy of core metrics, available media, maintenance and efficient historical filtering. Shares, saves, bookmarks and repost counts or ranks are optional only if reliable and inexpensive. Never trade reliability or materially increase cost or complexity for them.

Individual URL Import accepts original Instagram posts, Reels and carousels, TikTok videos and photo posts, and supported Instagram Story and Highlight URLs. Keep manual files available. Prefer an exact Story request, verify identity and avoid automatic collection retrieval. Offer explicit account browsing where supported.

## Content Discovery

Provide a dedicated account workspace with Instagram or TikTok, username or profile URL, and Reels/videos, photos/carousels or all feed content. Combine one time period with one maximum in every search.

- Last 7, 30, 90 or 180 days, last year, all available history or custom dates. Show start and end only for custom.
- Retrieve at most 50, 100, 200, 500 or 1,000. Display 10, 25 or 50.
- Rank by views, likes, comments or publication date, highest or newest first. Allow hiding previously used items without refetching. Exclude engagement scores and views per day.

Select eligible type and dates first, take the newest eligible items up to the maximum, then apply local visibility, ranking and display limits. For October 1–31 and 200, rank only the newest 200 matching October items or all matches if fewer. Label rankings as within the retrieved sample. Never infer complete account coverage from a capped result.

Validate date boundaries, ordering, pinned content, pagination and charges before enabling live history. Avoid out-of-range retrieval and explain limitations before spending. Never silently substitute an unbounded scan or a recent sample for an older window. No separate full-range mode, Reel count step, unlimited retrieval or user spend field. Quantity controls expected cost. Show estimates where defensible, preserve backend reservations, duplicate prevention, reconciliation and actual cost records. Cache results by owner and retrieval scope, excluding local display, ranking and visibility options.

Show thumbnails, photo/video previews, available metrics, dates, source links, usage indicators and single/multiple selection in a grid. Retrieve metadata and previews first. Only download originals and persist media for selected items. Associate with destination model and route to generation or direct review. Preserve shared ordered carousel usage and success-only automatic tracking. No manual use entry or reuse confirmation.

## Stories & Highlights

Separate Instagram workspace, default Highlights. Search username or profile URL, list available collections with names and covers where available, open collections, preview photos/videos and import one or many selected items. Add Current Stories only with support at proportionate cost and complexity. No ranking, complex date filters or separate production workflow.

## Reference Profiles

In each model workspace, add, view, open, copy and remove saved accounts. Keep only platform, username and profile URL linked to the model. Saving is local and free. No benchmark categories, primary/secondary labels, notes, monitoring, scheduled fetches or performance tracking. Keep separate from destination accounts and master images.

## Boundaries

Preserve manual imports, private storage, file and job deduplication, ordering, model routing, security, persistence and recovery. Keep components modular. Defer generation, processing, publishing, autonomous research and the comprehensive redesign to their approved phases. No new paid services or production deployment.
