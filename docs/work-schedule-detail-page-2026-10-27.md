# Work schedule document workspace

Clicking the quotation/invoice number in a work schedule now opens `/work-schedules/:scheduleId` in the same browser tab. The dedicated URL can be loaded directly, and All work schedules returns to the list. The completed-work View invoice/Create final invoice actions keep their existing behavior.

The dedicated page reuses the existing schedule details, payment actions, painter assignment and work-progress controls. Its quotation lines use the same `QuotationDocumentItems`, mobile cards and item-detail popup as the quotation document. Original categories, room/surface, descriptions, brand/product, coats, quantity, rates and line totals come from the existing authorized quotation API.

Service / Product Category filters the quotation lines and corresponding work checklist and notes by original quotation item ID. All categories restores every line; filtering does not edit lines, discard progress drafts or change full quotation totals. Both contractor serializer fields and the customer's named-string response shape are supported. Empty, loading, retry and unavailable-schedule states are included.

No backend permissions, pricing calculations or database schema were changed. Customers use the existing customer quotation endpoint, while schedule visibility and progress updates retain their existing authorization. Private contractor notes remain hidden from customers.

## Files

- `frontend/src/pages/WorkSchedules.jsx`: number link and dedicated schedule workspace using existing actions.
- `frontend/src/App.jsx`: detail route.
- `frontend/src/components/ScheduleQuotationItems.jsx`: original quotation presentation and category filter.
- `frontend/src/components/ScheduleWorkItems.jsx`: initially expanded standalone workspace; category filtering across checklist, notes and latest updates.
- `frontend/src/utils/scheduleCategory.js`: shared display-based category matching.
- `frontend/src/pages/jobs-schedules.css`: scoped standalone spacing and mobile adjustments.
- Both analytics taxonomy JSON files: regenerated to include the real new route (87 templates).
- Tests: `ScheduleQuotationItems.test.mjs`, `schedule-work-items.test.mjs`, `scheduleCategory.test.mjs`, `salesHandoffs.integration.test.mjs`.
- QA: `qa/schedule_detail_page_check.py`; the existing disposable `backend/qa/schedule_work_browser_server.py` has an optional `--categories` fixture mode.

## Verification

- 40 focused frontend tests passed, including existing schedule workflows and analytics route parity.
- Existing backend work-item suite: 9 tests run, 8 passed, one PostgreSQL-only concurrency test skipped by the SQLite runner.
- Targeted Oxlint, contract TypeScript check and production build passed. Build used a process-only synthetic HTTPS API URL; environment files were unchanged.
- Real Python Playwright check passed new-tab navigation, preserved original tab, shared quotation table/item popup, category filtering for both roles, checklist/notes filtering, customer private-note protection and an inaccessible schedule's empty state.
- No horizontal document overflow at 360, 390, 430, 768 or 1440 pixels. Desktop and mobile captures were inspected; mobile currency spacing was adjusted.
- Evidence: `docs/previews/schedule-detail-page-2026-10-27/result.json` and `items-*.png`; test/build logs are under ignored `output/schedule-page-tests.txt`, `schedule-detail-backend-tests.txt`, `schedule-detail-build.txt`.

Browser QA used disposable records and existing real APIs, never an existing account's business data. No deployment was performed.

## Same-tab, single-line follow-up

The current navigation uses the dedicated schedule URL in the same tab. Checklist item headers contain only room, surface, quantity/unit, service and product on a single line. Separate description, coats and brand sublines have been removed. Long rows scroll horizontally within the header at narrow widths rather than wrapping or overflowing the page.

No steps yet and Add custom step sit beside each other, including when a line is collapsed. Clicking or using Enter adds a step, expands the line and focuses its name field. Clean empty lines have no redundant save footer; removing the final step still leaves an editable draft that can be saved.

The work-item response now adds an optional `surfaces` display array derived from existing quotation specification data. Existing fields, write payloads, saved scope snapshots and scope tokens remain unchanged. Old clients ignore the new field; the frontend tolerates it being absent. No migration is required.

Current verification: 42 focused frontend tests passed; backend work-item suite ran 10 tests with 9 passed and one PostgreSQL-only concurrency test skipped. Real browser verification covers same-tab URL navigation, nonwrapping scope rows, adjacent Add custom step, keyboard focus, persisted step saves, existing-note preservation, category filters, customer privacy and all five screen widths. Evidence is in the preview directory's result.json, checklist screenshots and empty-step-inline.png. Current logs: output/single-line-tests.txt, single-line-backend-tests.txt and single-line-build.txt.

## Phone card layout

At widths below 768px, checklist quotation lines become cards with labeled Room, Surface, Quantity, Service and Product values that wrap within the screen. Each work step has its own bordered card: checkbox/name first, then a full-width status selector underneath. Touch controls are larger on phones, and read-only status badges stack within the card too. The desktop/tablet layout at 768px and above retains its single-line headers and compact checklist rows. No saved-data, permissions or save-handler changes were needed.

The real browser check confirms no horizontal scrolling in the phone scope header, step card or document at 360, 390 and 430px, with checkbox/status vertical stacking. It also verifies the original desktop layout at 768/1440px and step saving, focus, filters and customer privacy. All 42 focused tests, targeted lint and the production build passed. Screenshots were inspected at 360 and 1440px. Logs: output/mobile-checklist-tests.txt and output/mobile-checklist-build.txt.

## Compact checklist follow-up

Removed the line-note editor and note panels from the checklist and Status view. Stored notes are preserved in existing save payloads; this is a presentation change, not data deletion. Status is now a read-only progress summary. Each quotation line has a full-width checklist with compact row separators, 16px checkboxes inside 32px click targets, 32px step-name/status fields and an inline save footer. Mobile rows stack the status selector without restoring large card layouts. Category filtering, unsaved drafts, conflict handling and explicit per-line saves remain.

Verification: 41 focused frontend tests pass, including note preservation and draft recovery. The real browser test renames/checks a step, saves, reloads and confirms persistence while preserving the existing note. It checks absence of note editors, small control dimensions, customer permissions and all five widths. Screenshots include `checklist-{360,390,430,768,1440}.png`. Targeted lint and production build passed; logs are `output/compact-checklist-tests.txt` and `output/compact-checklist-build.txt`. Independent code review found no blocking regression.

## Room, service and product header correction

Current mobile cards and desktop headers resolve room names from the quotation's positive-quantity room contributions. Service, product and unit labels use saved snapshots with custom/master-name fallbacks, matching the quotation. This fixes grouped rooms showing General and legacy named services/products showing dashes. Records without those values retain their empty fallback; no names are fabricated.

`backend/jobs/schedule_work_items.py` adds optional `display_scope` labels to GET and save responses and joins the relevant master records in the existing query. The frontend prefers those display values and remains compatible with older responses. Stored work scopes, conflict tokens, prices, notes, permissions and database schema are unchanged. Shared quotation label helpers ignore malformed legacy room contributions safely.

Changed source: `backend/jobs/schedule_work_items.py`, `backend/quotations/quotation_pdf_labels.py`, `frontend/src/components/ScheduleWorkItems.jsx`. Regression coverage: backend work-item tests, frontend component tests and the existing disposable browser fixture/check.

Verification: 43 focused frontend tests passed; 34 backend tests passed, with one PostgreSQL-only concurrency test skipped by SQLite. Targeted lint and the production build passed. Real Python Playwright checks verify room/service/product names in the headers at 360, 390, 430, 768 and 1440px, plus saved step edits, category filtering and customer privacy. Mobile cards still fit without horizontal scrolling; desktop layout is preserved. Independent review found no remaining material issue. Evidence: the preview directory's result.json and refreshed screenshots; output/schedule-header-tests.txt and output/schedule-header-build.txt. No deployment or existing business-data writes were performed.
