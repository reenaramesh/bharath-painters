# Customer and painter module connections — 22 October 2026

Implemented in the current local checkout. Frontend runs on 5173 and backend on 8000. Existing customer identities, document snapshots, record IDs, approval rules and financial calculations are preserved. No migration is added by this repair; website, Facebook and WhatsApp integrations remain deferred.

## Repairs

- Schedule, assignment and work-photo projections use the issuing contractor's saved customer name. The customer portal retains its own profile name. Two contractors can share one customer identity without sharing their private contact details.
- Completion requires at least one participating painter and completion by every participant. Declined and released assignments are excluded. Schedule completion is saved before quotation completion so the existing lead signal reads the completed schedule. Completed, unpaid work stays open for collection.
- Assignment responses add `can_view_project`. Declined/released painters retain their own history, agreement and earnings, while customer/site/scope/live dates are redacted and project actions, attendance, calendar entries and photos are denied. Financial periods and amounts remain unchanged.
- Connected-contractor dashboard counts use only the signed-in painter's eligible assignments and the existing schedule/date rules.
- The employee context now includes its owned `contractor_id`, restoring assignment check-in. Attendance still requires contractor approval before earnings are posted.
- Assignment panels have independent loading, error and retry states. Mobile filters retain full button widths inside a bounded scrolling region. Separators render correctly. Freelance earnings show assignment wording; employee salary, attendance, overtime and wage ledgers remain available. Numeric and decimal-string API amounts both render as rupees.

## Photo access

The existing `image` response key now contains a signed, viewer-specific URL to `GET /api/jobs/work-photos/<id>/image/`. Links expire after 15 minutes and recheck the viewer's current active account and project permission on every request. Responses use private/no-store caching. The gallery refreshes links every ten minutes while visible and when returning to the tab, ignoring outdated responses.

Direct Django media delivery of `work_photos` is blocked, including canonical path aliases. Other media remains available. Photo mutations lock the schedule and requesting painter assignment before rechecking permission. Attendance uses PostgreSQL NO KEY UPDATE locks before the membership lock, allowing foreign-key checks while serialising status changes.

**Production routing requirement:** any nginx, CDN or storage bucket serving media directly must exclude `work_photos` from public delivery. Keep those files private and send the signed image endpoint through Django. This repository has no production media configuration to update; no deployment was performed. PostgreSQL lock ordering was reviewed statically; automated regression tests used SQLite.

## Verification

- Backend workflow/permission regressions: **256 tests, OK, 7 skipped**. Includes **17 new customer/painter regressions** covering private projections, participant completion, unpaid lead state, restricted actions/history/earnings, employer context, personal counts, isolation, protected photo delivery/path aliases and revocation between precheck and write.
- Frontend lint, contract type checks and production build: successful. Existing unrelated lint warnings remain.
- Django system check: no errors; existing local recovery-email backend warning remains. `makemigrations --check --dry-run`: no changes detected. `git diff --check`: successful.
- Native Python Playwright real-API journey: **40 screen checks**, contractor/customer/employee/freelance at **360, 390, 768 and 1440px**, no page overflow or JavaScript page errors. Verified one customer sees both businesses' shared quotations; contractor/painter contact isolation; employee check-in and approval posts 700; freelance agreed earnings remain 1500; both rupee amounts render; gallery images load and refresh on focus; both participants complete while a third is declined; schedule/quotation/lead finish together and unpaid lead stays open; foreign lead access is denied; restricted history/earnings remain and unassigned count is zero.
- Separate mocked browser checks cover independent assignment-panel failures/retries, restricted UI, filter widths, employee separators and freelance navigation/amounts.
- Browser writes and fixture images were confined to the disposable QA database/media directory. Working customer/job records were not changed for testing.

## Reproduction and evidence

- `backend/jobs/test_customer_painter_connections.py`
- `backend/qa/customer_painter_browser_server.py`: seeds only the explicitly named disposable `.qa-temp/customer-save-browser.sqlite3` database, then serves QA API on 8007. It raises only the disposable server's login throttle for multi-account testing.
- `qa/customer_painter_journey_check.py`: run with native Python Playwright after QA server readiness.
- `qa/customer_painter_connections_check.py`: isolated response/failure checks against the running frontend.
- `output/customer-painter-connections/journey/results.json` and screenshots: real-API evidence.
- `output/customer-painter-connections/ui/results.json` and screenshots: failure/retry checks.
- `backend/.runtime-logs/customer-painter-regression.log`: backend regression evidence.

The isolated QA server is stopped after verification. Local frontend and backend remain running for review.
