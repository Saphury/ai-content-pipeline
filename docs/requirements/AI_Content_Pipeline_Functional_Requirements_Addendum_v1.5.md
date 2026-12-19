# AI Content Pipeline — Functional Requirements Addendum v1.5

This owner decision supersedes Phase 01's explicit reuse acknowledgment and C4's manual workflow. Earlier requirements otherwise stand.

Show Unused until a successful qualifying activity exists. Show Previously used as a non-blocking indicator and keep read-only history with model, phase, timestamp and operation identity. Keep earlier manual entries as historical information only. Reuse across active models needs no extra confirmation. Treat an ordered carousel as one source.

D must write one event after successful generation with a durable usable output. E must write one after a successful direct-review handoff. Never count browsing, import, selection, preview, download, submission, failure or cancellation. Reconcile uncertain results before counting. Preserve prior successes after later failures.

Deduplicate files and repeated workflow events. Retain separate job and cost safeguards against duplicate submission before any external request. Deliberate new work gets a new operation ID. Defer workflow execution and automatic writers to D and E.
