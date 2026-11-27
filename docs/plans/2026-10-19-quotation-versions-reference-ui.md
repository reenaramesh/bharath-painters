# Quotation editing and reference UI implementation plan

> **For agentic workers:** Use subagent-driven-development for the independent PDF task and independent review; root owns quotation versioning, alignment and shared visual integration.

**Goal:** Implement the user-approved quotation alignment, deductions-only report detail, versioned editing at every stage, and compact pastel-icon styling from the supplied dashboard references.

**Architecture:** Preserve historical quotation rows and operational links. Save edits as a new private Draft version with an explicit source and family-wide next version, using existing editors and revision comparisons. Leave customer-initiated revision behavior intact. Apply shared visual rules with readable mobile inputs and focus states.

**Tech Stack:** Django REST, React/Vite, ReportLab, Python Playwright, Node tests, disposable PostgreSQL.

## Approved design
Contractor brand/details right on desktop and left on mobile. Original measurement tables/totals stay; only effective deductions get separate explanation, without repeated reconciliation/addition/reference lists. Each saved edit creates a new quotation version; previous versions and invoices/schedules stay intact. Icons, tabs and cards use compact text, coloured pastel tiles and restrained shadows matching user screenshots and https://bharath-painters-chi.vercel.app/dashboard.

## Steps
- [x] PDF: reproduce over-detailed report in tests; retain original tables and effective deduction section; update PDF tests, render and visually verify normal/percentage/ignored/addition/fractional cases.
- [x] Versioning: test draft and issued stages, ownership, stale edit, latest numbering, repeat save and linked operational records. Add transactional save-as-version API using existing draft validation without changing old rows or customer response state. Wire editor/detail actions and history.
- [x] Alignment: remove unconditional desktop alignment leaking into mobile; verify contractor logo/contact position and full content at 360/390/430/768/1440px.
- [x] Shared UI: refine existing icon tile/card/tab selectors, preserving semantics, readable small text, mobile inputs, focus and reduced motion; inspect affected representative screens.
- [x] Review spec, quality and security, resolve findings, run relevant backend/frontend checks/build and real browser editing, PDF preview and responsive checks. Back up local SQLite before any needed additive migration; no commits, deployment or user-service restarts.

Existing workspace is intentionally dirty and is the user's active frontend; preserve unrelated changes and use isolated test databases/services rather than a checkout that omits prior authorized work.

Additional authorized work: sign-in language selector moved inside card; authenticated pages keep a single top-header selector. Verified in responsive browser run.
