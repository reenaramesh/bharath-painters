# Leads and follow-ups implementation

The local application now opens `/opportunities` as the contractor's daily action workspace. The default is Due today, with Overdue, Needs action, Awaiting decision, Work in progress and Payment pending queues. Desktop uses a compact list; mobile uses cards. Each record has one primary next action, a visible date when applicable, and a detail page.

## Capture and customer identity

New lead has separate **Find customer** and **Add customer** actions. Find customer opens a searchable saved-contact popup with names and phone numbers; Change customer opens the same list. The popup uses the existing contractor-scoped contact list, marks restricted/disabled contacts unavailable, and refreshes the selected customer's details before use. Loading, retry, empty/search-empty states, keyboard dismissal, focus return and ignored responses after closing are covered.

Add customer uses the existing phone-first dialog, including the approved New client! card above the phone field and duplicate-save safeguards. Existing contacts are selected without recreation. Customer identity remains shared by normalized phone; contractor contact details and business records remain separate. This UI update adds no backend routes or database migration.

Before a new enquiry is saved, the screen checks that contractor's open enquiries for the selected customer. It offers continuing an existing enquiry or explicitly creating a separate requirement. A stable submission key handles retries without duplicating the lead or first follow-up.

Capture includes requested service/enquiry and requirement details. Source and source details appear only for customers newly added to this contractor through the current Add customer flow; saved contacts automatically use Existing Customer with no source details. Property, service category, estimate, priority, expected start, visit requirement and private notes remain available. Sources are Google Search, Google Business Profile, Google Ads, Website, WhatsApp, Phone Call, Facebook, Instagram, Referral, Existing Customer, Walk-in and Other. Customer app enquiries are labelled automatically. These labels do not enable external integrations.

**Latest batch: verification deferred.** Property-form simplification and conditional new-customer source fields were implemented after the verification results below. No tests/builds/browser checks were run for this batch at the user's request. See [the change notes and combined verification checklist](property-lead-entry-simplification-2026-10-22.md).

## Connected journey

**Lead assignment batch: verification deferred.** Active in-house employee delegation and the desktop right-side/mobile top action list are implemented in source. This batch adds migration 0132 for follow-up actors; no tests, frontend checks or browser walkthroughs were run. See [assignment behaviour and combined verification checklist](lead-assignment-action-list-2026-10-22.md). Earlier verification results below do not cover this batch.

Enquiry → Contact → Visit/area calculation as needed → Quotation → Acceptance → Work scheduling → In progress → Work completed → Payment settled → Closed.

- Follow-ups record method, outcome, notes, next action and due time. They reuse CustomerFollowUp so customer details and the existing task screen stay synchronized. Display/input uses India time; timestamps remain timezone aware.
- Detail shows service and requirements, current phase, next action, linked visits, area calculations through the property, quotation versions, work schedules, payments and chronological history.
- Quotation drafts remain distinct from sent/customer-viewed quotations. Acceptance and actual schedule progress drive work phases; manually changing a lead cannot manufacture quotation approval or completed work.
- Revisions preserve existing fulfillment evidence and finances. Customer-requested revisions use existing quote-specific acceptance history, receipt acceptance or a live schedule. Approval of a revised completed job retains its completed status and invoice action.
- Finance groups quotation versions into proposal families. Each family's valid invoice supplies total and payments, avoiding double counting advance receipts. A completed lead stays active until every work family has a final invoice and its balance is settled. Collections and scheduling actions target the unresolved invoice or actual active schedule, including when several quotations belong to the same enquiry.
- Explicit Lost/Cancelled outcomes remain closed and require deliberate reopening. Private notes remain private.

## API and ownership

Existing list, creation, update and customer/task routes remain in place, with additive fields and responses. New authenticated contractor routes:

- `GET /api/quotations/leads/<id>/`: owned detail and activity.
- `GET /api/quotations/leads/summary/`: counts for daily queues, respecting base search/source/customer filters.
- `GET|POST /api/quotations/leads/<id>/follow-ups/`: shared task/activity records, including idempotent submissions.

Lead, customer, property, assignment, quotation family, schedule, receipt and invoice associations are checked against contractor ownership. A second contractor using the same customer phone cannot retrieve or modify the first contractor's leads or include their finances in totals.

## Local database

Applied migrations 0129–0131 add source detail, submission keys, follow-up next action and targeted restoration of prematurely archived active/unpaid leads. IDs, reference numbers and history are retained. Existing customer migrations 0127–0128 are preserved.

The local SQLite database was backed up to `backend/.runtime-logs/db-before-lead-workspace-20261022.sqlite3`. Before/after comparisons confirmed unchanged customer identities, lead references/ownership, quotation links and explicit customer restrictions. Browser writes use the isolated `.qa-temp/customer-save-browser.sqlite3`, never the working database.

## Verification

- Backend workflow, permissions, validation, revisions, multi-family finances and real simultaneous duplicate submission coverage in `backend/quotations/test_lead_workspace.py`.
- Broad regression suite across quotations, billing, accounts, call inbox and jobs: 739 tests, OK with 12 skipped. Focused customer-save, lookup, lead, dashboard and jobs suite: 80 tests, OK.
- Frontend contract typecheck, eight passing contract tests, targeted lint and production build all passed. Django schema check reported no pending model changes.
- Native Python Playwright walkthrough at desktop 1440px and mobile 390px: saved-contact popup selection, existing enquiry choice, service/source capture, shared follow-up, visit scheduling, draft/sent distinction, customer approval, unpaid completion, collection through the invoice form, settled history and a second contractor's denied access. The full walkthrough passed again after separating Find customer and Add customer.
- Browser script: `qa/lead_workspace_check.py`; results/screenshots: `output/lead-workspace/`. Regression logs are in `backend/.runtime-logs/` and browser/build logs in `.runtime-logs/`.
- Separate find/add UI regression: `qa/lead_customer_picker_check.py`, passing at 360, 390, 768 and 1440px. Covers saved-list/name/phone search, selection, restricted and disabled contacts, restrictions changing after listing, delayed selection after closing, loading/retry/empty states, keyboard focus return, and the preserved phone-first Add customer flow. Evidence: `output/lead-customer-picker/`. Frontend lint, contract checks and build pass; existing unrelated lint warnings remain.

Website, Facebook and WhatsApp automatic capture remain deferred. This is a local implementation; no production deployment was performed.
