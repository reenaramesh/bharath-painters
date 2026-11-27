# Workflow connections — implementation and verification

Scope: A2, A3, C1, C2, D1 and E1 from the missing-workflows report. Existing screens, approvals, accounting and UI components are retained. The assessment below distinguishes the missing handoff from functionality that already existed.

| Item | Cross-check | Implemented connection |
|---|---|---|
| A2 | Final invoice creation and advance reconciliation already existed; the dashboard prompt was missing. | Completed/unbilled dashboard queue opens existing quotation HSN setup. Issuing the invoice remains an explicit action. |
| A3 | Invoice balances and finance reports existed separately; dashboard monetary visibility was missing. | Outstanding and overdue collections plus requested advances and customer-submitted advances awaiting confirmation. Overdue uses a positive remaining balance and a due date before today; cancelled invoices are excluded. Collection links open all dates in the existing invoice register. |
| C1 | Completion APIs existed; quotation/measurement handoffs and visible query prefill were missing. | Complete-and-continue actions, correct customer/property/lead prefill, and owned measurement continuation. Failed completion does not navigate; elapsed time does not complete a visit automatically. |
| C2 | Proposal/payment actions existed; dashboard queue and existing-schedule deep links were disconnected. | Revision-aware kickoff queue, full kickoff view, valid proposals and existing schedule/payment expansion. Date confirmation and received-advance rules remain in force. |
| D1 | Approval/correction/extra-work decisions existed; main-contractor dashboard attention was missing. | Owned submitted-work and pending extra-work alerts link to current decision controls. Received orders do not become main-contractor approvals. |
| E1 | Customer matching/creation and lead conversion existed; conversion-to-booking and dashboard attention were missing. | Caller attention and a customer/visit dialog reuse consent and activation flows. One event creates at most one existing SITE_VISIT follow-up, with retry protection and current authorization checks. |

Queue previews are bounded to six rows with full counts and a Show more action. Dashboard reads do not create invoices, change statuses, accept quotes or approve work. Existing menu visibility is preserved. Customer names/search respect current consent and contractor-owned saved contacts, including after disconnection. New-customer activation sharing remains an explicit action. Invoice collection filtering uses the server's overdue flag so browser timezone differences cannot disagree with dashboard balances; older API responses retain their date-based fallback. The flag is hidden from customers without payment-view permission.

Security review identified and corrected consent-name disclosure, a lost activation-share handoff, and customer/connection lock ordering. Customer-first NO KEY UPDATE locks preserve existing foreign-key workflows. Two deterministic PostgreSQL regressions reproduced the old failures before the fix.

## Verification ledger

- Backend: 94 focused tests passed in 81.956 seconds on disposable PostgreSQL, covering workflow queues, booking/consent, customer creation/saved contacts/share links, concurrency, subcontract attention, invoice editing/payment history, and GST/non-GST standalone invoicing.
- Migration graph/model comparison: no unrecorded model migrations.
- Frontend: 256 tests and 8 financial contract tests passed, with no failures or skips. Typecheck, lint and production build passed; existing lint warnings remain.
- Browser: all 5 real React/Django/PostgreSQL journeys passed, covering all 6 requested connections. Sixty screenshots cover widths 360, 390, 430, 768 and 1440; representative screenshots were visually inspected. No unexpected API failures, JavaScript errors or external requests occurred. Intentional 503 failures verified visit-completion and booking retry behavior. The final visit and call reruns passed in 56.347 and 81.748 seconds respectively.
- Phone visit details/actions now stack with browser assertions for readable detail width and action placement. Measurement continuation waits for the loaded workspace and its existing Submit control before capture.
- Owned temporary Vite (5187) and disposable PostgreSQL (62691) are stopped. User frontend 5174/backend 8000 and the separate project on 5173 remain running.

Browser evidence: `finance-result.json`, `kickoff-result.json`, `visits-result.json`, `calls-result.json` and `subcontracts-result.json` under ignored `output/workflow-connections/`. Final rerun logs are `browser-final-visits.log` and `browser-final-calls.log`. The 94 backend tests and frontend suites are focused regression evidence, not a claim that every application module received a new full audit.

The new nullable call booking relation is supplied by `call_inbox.0002_callinboxevent_booked_follow_up`. It was verified on disposable test databases, then applied to local development SQLite after a verified SQLite backup and a migration plan showing only this one nullable field. A read-only query of all five dashboard sections passed against the local database. No production migration, business-data backfill, external message, commit, push or deployment was performed. Evidence is under ignored `output/workflow-connections/`; signed URLs and database connection credentials must remain private.

## Local frontend status

Port 5173 belongs to the separate DK Home project. Bharath Painters runs at http://127.0.0.1:5174/ and serves the new workflow component; its API proxy reaches backend port 8000 (authentication response 401, rather than a connection/proxy failure). Real Chromium loaded its mobile login screen with no JavaScript errors or horizontal overflow. Screenshot review also found and corrected a narrow site-visit details column on phones: visit details and actions now stack below 768px, with desktop behavior preserved. Vite remaining open in the terminal is normal server operation. No other project server was stopped.
