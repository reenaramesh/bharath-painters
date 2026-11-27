# Contractor-controlled start and concise schedule cards

Approved request: Start work independently of customer/painter approvals, team assignment, payment confirmation and planned date. Keep suggested work steps optional.

## Behavior

The existing contractor-owned START endpoint accepts pending or confirmed schedules. It retains quotation/schedule row locks, rejects repeated or terminal starts, records the work timestamp and advances the quotation status. It does not change customer/contractor acceptance flags, painter consent or payments. Both Start work entry points use the same eligibility rule. Work-step updates still require an explicit start.

Payments remain available while work is in progress, with the existing receipt, ownership and remaining-balance validation. The payment card shows advance amount, readable payment status, mode/reference and a concise receipt download. Confirmed payments display Paid. Three equal-width detail cards stack below 900px.

Work lines have individual cards, balanced checklist/note columns, compact step rows and one status control per editable step. Empty lines have no default steps. Suggested steps remain behind a closed optional disclosure; contractors can add blank custom steps.

Completion and painter self-service rules are unchanged. This request changes the contractor's start decision only.

## Verification

- Backend: 60 tests run, 59 passed, one PostgreSQL-only concurrency test skipped. Disposable schema, synthetic signing key and local-memory email only. Evidence: `output/contractor-start-backend.txt`.
- Frontend: 26 focused tests passed, including independent start, preserved response/error handling, optional empty steps and payment label. Evidence: `output/contractor-start-frontend-final.txt`.
- Focused lint passed; production build passed with synthetic HTTPS API URL. Evidence: `output/contractor-start-build-final.txt`.
- Python Playwright exercised real disposable API + React, pending/unpaid start with unaccepted painter, work-step save, keyboard tabs, private-note access and 360/390/768/1440px layouts. Separate finance check recorded payment after start, checked preserved consent, receipt details and equal/stacked card layouts.
- Visually inspected desktop/mobile work-line and finance-card screenshots under `docs/previews/stitch-schedule-work-2026-10-26/` and `docs/previews/contractor-schedule-cards-2026-10-26/`.

Existing uncommitted work was preserved. No migrations, deployment, production data writes or external messages.
