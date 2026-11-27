# Workflow Connections Implementation Plan

> Use subagent-driven-development for independent sales and call-inbox work, then spec/quality/security review. Preserve the existing dirty feature branch and snapshot touched files; no commit/push is authorized by this plan.

**Goal:** Connect A2/A3/C1/C2/D1/E1 through existing contractor screens and authoritative actions.

**Architecture:** An additive dashboard helper supplies owned finance and action queues; existing screens remain the mutation destinations. Sales handoffs reuse completion/measurement/quotation/schedule APIs. A nullable booked-follow-up relation makes call conversion retry-safe. Keep old response fields and endpoints intact.

**Tech Stack:** Django REST, PostgreSQL, React/Vite, node:test, Python Playwright.

### Task 1 — Dashboard backend (root)
- [x] Snapshot current touched dashboard/backend files under ignored `output/workflow-connections/baseline/`.
- [x] Write failing focused tests in `backend/quotations/test_workflow_dashboard.py`: owner isolation, overdue/local dates/zero and cancelled balances, completed-unbilled queue, revision-aware kickoff, advance stages, owned subcontract alerts, unreviewed calls, bounded previews/full counts, no GET mutations.
- [x] Implement `backend/quotations/workflow_dashboard.py` and call it additively from `ContractorCrmDashboardView` in `views.py`. Keep finance arithmetic Decimal and all existing counts/sections intact.
- [x] Run new cases through `qa/application_audit_run.py backend ... --name workflow_connections --keepdb` on the disposable cluster; verify red then green.

### Task 2 — Sales handoffs (isolated frontend ownership)
- [x] Add failing helper tests for completion endpoints, safe handoff URLs and schedule query resolution. Preserve synthetic task customer in `siteVisitFollowups.js` and its tests.
- [x] Modify only `SiteVisits.jsx`, `QuotationBuilder.jsx`, `WorkSchedules.jsx` and new focused helper/tests: complete before navigation, resume own measurement, visibly prefill customer, open existing schedule details or valid proposal. Preserve errors and current date-confirmation/payment rules.
- [x] Verify helper tests and existing scheduling/site-visit regressions; no backend state logic duplication.

### Task 3 — Call conversion (isolated inbox ownership)
- [x] Add tests for owner/consent/normalized-mobile checks, retry/concurrent booking, invalid input rollback, blocked callers and one follow-up. Observe red.
- [x] Add nullable one-to-one `booked_follow_up` on `CallInboxEvent`, additive migration and owner-only booking endpoint in `backend/call_inbox`. Reuse existing authorization and notification semantics; do not store booking pointers in contact JSON.
- [x] Add reusable conversion dialog and selected-event deep link to `CallInbox.jsx`. Reuse canonical customer create/link and approval sharing; keep pending consent distinct from a booked visit and retain form values.
- [x] Verify focused tests through the guarded runner on a separate test DB name; run existing call-inbox/customer-consent tests.

### Task 4 — Dashboard UI and destinations (root)
- [x] Add a focused `ContractorWorkflowAttention.jsx` using shared cards/stats/buttons and existing CSS patterns; preserve menu visibility and missing-payload compatibility.
- [x] Wire completed-invoice prompt to the existing HSN setup via explicit query action in `QuotationDetail.jsx`; preserve its final create click. Surface monetary totals, kickoff stages, review/extra-work alerts and call lead actions.
- [x] Ensure full queues remain discoverable beyond previews through filtered existing destinations; add only small query/anchor handling where necessary. Refresh when returning to dashboard.

### Task 5 — Verification and review
- [x] Integrate independent diffs, run spec/quality review and a blocking security review for ownership, financial accuracy and call booking/concurrency. Resolve findings.
- [x] Run focused backend regressions and frontend utility/contracts/typecheck/lint/build after final edits. Preserve earlier employee work and verify its existing QA result separately.
- [x] Add/run actual Vite + isolated Django/PostgreSQL browser journeys for all six connections, including failure retention, explicit confirmation, and phone/tablet/desktop screenshots; inspect images.
- [x] Record exact results and limitations in a workflow report, stop only owned temporary servers/cluster after all tests finish. No production migration, business-data backfill, external message, commit, push or deployment. Local development call migration is applied only after backup and a single-operation migration-plan check.
