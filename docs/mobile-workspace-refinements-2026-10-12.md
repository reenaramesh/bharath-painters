# Mobile workspace refinements - 12 October 2026

Implemented on main; changes remain uncommitted. Existing earlier quotation changes are preserved. No deployment, production data writes, database migrations or regular-index staging.

## Requested changes

| Feature | Correction | Verification |
| --- | --- | --- |
| Dashboard | Compact Refresh at the top right on contractor/customer dashboards; painter's existing Refresh remains there. Share App is last in the shared scrolling shortcuts. | Three role dashboards at five widths; Refresh bounds and Share position checked. |
| Customer tabs | Directory and tab counts use consistent, deduplicated permitted customer/connection records. Pending saved contacts are included even when they are represented only in customer data. Connection rows retain their actual request identifiers; request actions require those identifiers. | Pending, declined, reconnect and blocked tabs populated and opened through real test APIs; unit coverage for fallback records and duplicate prevention. |
| Customer initials | Neutral grey initials, transparent jump-button backgrounds and plain group headings. | Theme override removed locally; computed text colour verified and screenshots inspected. |
| Work schedules | Thin scrollbar with padding below the controls, smaller filter spacing and retained 44px touch targets. | Customer and contractor layouts checked at all five widths; no page horizontal overflow. |
| Work Changes | Compact square summaries in one row on mobile, including customer view. | Populated contractor/customer screenshots inspected. |
| Tasks | One set of compact count/filter cards, followed by compact records with phone, reschedule and complete actions; duplicate mobile accordion bars removed. | Filters, reschedule opening/cancel, actual Complete PATCH and persisted completion checked. |
| Work Orders | Compact square status filters and a mobile table with scope/reference, contractor, created/start dates, status and agreed value. All six sort controls retained. Mobile Value header uses the full Agreed value accessible name. | Status filtering, all six sorts in both directions, detail navigation and five-width screenshots. |
| Recent records | Mobile tasks, reschedules, schedules, work changes, site visits, job activity, customer follow-ups, CRM stage history and Work Order history use recent-first presentation. Schedules use existing updated_at metadata; task creation uses existing follow_up_date when needed. Work Orders default to upcoming open orders first, then recent open orders, with closed orders last. Explicit sort selection remains authoritative. | Unit ordering checks plus populated task/customer/CRM/Work Order history browser assertions. |

Desktop task groups and Work Order list layout are retained. Customer connection corrections apply consistently across viewport sizes; activation indicators and CRM lead statuses remain separate from connection status. Existing pricing, margin, Draft, Share, acceptance and revision handlers are preserved.

## Exact application files

- `frontend/src/components/MobileDashboardShortcuts.jsx`
- `frontend/src/pages/ContractorDashboard.jsx`
- `frontend/src/pages/CustomerDashboard.jsx`
- `frontend/src/pages/Customers.jsx`
- `frontend/src/pages/CustomerDetail.jsx`
- `frontend/src/pages/Tasks.jsx`
- `frontend/src/pages/WorkSchedules.jsx`
- `frontend/src/pages/WorkReschedules.jsx`
- `frontend/src/pages/WorkChanges.jsx`
- `frontend/src/pages/SubcontractWorkOrders.jsx`
- `frontend/src/pages/SubcontractWorkOrderDetail.jsx`
- `frontend/src/pages/SiteVisits.jsx`
- `frontend/src/pages/JobActivity.jsx`
- `frontend/src/pages/OpportunityDetail.jsx`
- `frontend/src/pages/subcontract-work-orders-list.css`
- `frontend/src/pages/mobile-workspace.css`
- `frontend/src/hooks/useMobileView.js`
- `frontend/src/utils/workspaceLists.js`
- `frontend/src/utils/siteVisitFollowups.js`

## Test and evidence files

- `frontend/src/utils/workspaceLists.test.mjs`: four focused tests for connection classification/deduplication, privacy-safe fallbacks, recent ordering and Work Order priority.
- `backend/qa/mobile_workspace_verification.py`: isolated native Python Playwright audit; temporary file database avoids shared in-memory SQLite concurrency stalls. Optional customer-only mode checks theme-neutral initials.
- `backend/qa/work_order_list_verification.py`: updated locators for retained desktop list and new mobile table.
- This report and logs/screenshots under `docs/previews/`.

## Executed results

- Frontend: **106 passed, 0 failed** (all frontend/src .test.mjs files).
- Backend: **37 passed, 0 failed**: saved contacts, activation status, outsourcing pricing and margins. Normal test migrations ran in an isolated database.
- Native Playwright: full three-role audit **passed in 56.544 seconds**, covering **80 screenshots** at 360, 390, 430, 768 and 1440px; no page exceptions or unexpected API failures.
- Native Work Order sorting audit: **passed in 16.210 seconds**, with five screenshots; all six column controls sort both ways and open the existing detail view.
- Native customer-initials audit: **passed in 15.871 seconds**, with ten updated screenshots and neutral text-colour assertions.
- Final production build: **passed in 12.58 seconds**.
- Scoped lint: no errors; pre-existing unused Target import warning in OpportunityDetail remains. Git whitespace check passed.

Screenshot review identified customer header/grid CSS precedence and alphabet theme overrides; these were corrected and affected screens recaptured. Early test attempts also exposed a shared SQLite test-server stall and fixture/locator issues; those were repaired before the passing runs. No final test failures remain.

## Review screenshots

- [Tasks, 360px](previews/mobile-workspace/contractor-tasks-360.png)
- [Work Order table, 360px](previews/work-order-list/list-360.png)
- [Customer initials, 390px](previews/mobile-workspace-customer-letters/contractor-customers-390.png)
- [Work schedules, 430px](previews/mobile-workspace/contractor-schedules-430.png)
- [Customer Work Changes, 390px](previews/mobile-workspace/customer-changes-390.png)
- [Customer dashboard, 360px](previews/mobile-workspace/customer-dashboard-360.png)
- [CRM timeline, 1440px](previews/mobile-workspace/contractor-crm-timeline-1440.png)

Full screenshot manifests and logs: `mobile-workspace/results.json`, `mobile-workspace-customer-letters/results.json`, `work-order-list/results.json`, `mobile-workspace-browser-final.log`, `mobile-workspace-order-sorting.log`, `mobile-workspace-customer-letters.log`, `mobile-workspace-frontend.log`, `mobile-workspace-backend.log`, `mobile-workspace-build.log`, `mobile-workspace-lint.log` under docs/previews.

## Compatibility and remaining scope

No database or published API changes. The site-visit frontend projection retains existing task creation metadata to sort its derived rows correctly. No pricing or historical agreement values changed. Full PDF, external WhatsApp/email sharing and acceptance scenarios were not rerun for this mobile presentation task; their handlers were not changed. No blocker remains for the requested mobile changes.

Checkpoint: `refs/checkpoints/mobile-workspace-2026-10-12`, commit `e81871afddf92719dd9dd1b21028eb92933dddca`, created with a temporary Git index. Pre-existing mobile application, QA and unrelated test changes remain outside this task.
