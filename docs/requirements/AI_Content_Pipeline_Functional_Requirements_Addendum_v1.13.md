# v1.13 — Creator reference profiles

Owner approved. Supersedes v1.12 for account identity, editing and filtering. Preserve one shared owner-only workspace with the compact 1:3 desktop layout and stacked mobile view. Keep the existing model entry points and initial filter. Each stable creator ID holds an optional name, one or both Instagram and TikTok handles, optional shared model tags and an immutable creation time. Preserve older rows and tags individually even when usernames match across platforms. Legacy records have no timestamp, so use ID order within the older group. Never infer links or merge records.

Normalize usernames and supported HTTPS profile URLs. Enforce uniqueness per platform. Conflicts must explain the problem without changing either creator. Edit names, accounts and tags together. Removing a handle requires another handle to remain. Global deletion requires explicit confirmation. Each handle opens and copies its own canonical link.

Count matching creators. Locally combine model, platform (including both), and partial case-insensitive name or handle search with optional @. Default to newest first, with oldest first and both alphabetical directions available. Use name, then Instagram, then TikTok for display and alphabetical sorting. Stabilize ties with creation order and ID. Preserve filters while editing. Reset clears filters and restores default order.

Offer applicable usernames and creator model tags in Discovery and Instagram-only Stories & Highlights. No external lookups, automated searches, paid calls or changes to manual entry, confirmations, spending limits, media or publishing. See [daily operations](../operations.md).
