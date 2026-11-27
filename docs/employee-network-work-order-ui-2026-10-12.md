# Employee, subcontractor and Work Order improvements

Date: 12 October 2026. Changes remain locally on `main`; nothing was deployed or pushed. Existing unrelated changes were preserved. Pre-edit checkpoint: `refs/checkpoints/employees-network-2026-10-12`, commit `dccd5b427c188899eae6c692d364048218788313`.

## Completed behaviour

| Feature | Previous issue | Correction | Verification |
| --- | --- | --- | --- |
| Employees | Large directory cards and limited detail discovery | Compact searchable table; click or keyboard-open the employee for full details, Edit and Delete | Create, edit, remove, restore and responsive browser checks passed |
| Delete employee | Existing physical-delete endpoint cascades into attendance and wage records | Confirmed removal uses the existing `is_active` flag; Include removed employees and Edit allow restoration | Backend history-preservation tests and browser removal/restoration passed |
| Attendance | One day per save | Month calendar with day checkboxes, Select all past days and Clear; future days remain disabled | Multiple selected days saved once, unchecked saved day retained, failure input retention and transaction rollback passed |
| Employee shortcuts | Attendance, wages, bonus and leave actions were scattered | Scrolling Employees, Create employee, Attendance, Wages, Extra bonus and Leaves links; employee selection carries the requested section | Browser navigation and existing wage/bonus APIs passed |
| Wages and leave | No clear wage-transaction entry from full employee detail | Existing payment/earning/advance ledger controls and bonus workflow; leave entry and saved leave records use existing attendance `LEAVE` status | Payment and bonus creation, leave navigation and painter earnings passed |
| Subcontractors | Card rows and inconsistent shared profile destinations | Compact connected/request/history/search tables; full shared profile opens on selection; contact and connection actions retained | Incoming Accept/Reject controls, search-to-profile and profile sharing passed |
| Profile format | Some shared/customer links opened older verification HTML | Reuse the existing contractor profile view for network, owner, customer, painter and public share links | Owner, customer, painter and guest browser checks, public route/privacy and PDF regressions passed |
| Work Orders versus Subcontractors | Labels mixed agreements with people | Separate sidebar sections, dashboard shortcuts and two clear navigation tabs; Work Orders list retains filtering, sorting and draft actions | Browser navigation and existing Work Order API regressions passed |
| Create Work Order popup | Large text and weak source grouping | Smaller headings and labels; grouped source fields, compact section spacing, existing pricing and allocation controls | Full two-vendor allocation, margin/GST, Save Draft and reopening passed |
| Floating quick actions | No compact expandable communication shortcuts | Bottom-right button expands vertically into Messages, Follow-ups and Site visits; respects role/menu access, closes on outside click or Escape, stays above mobile navigation and hides behind native dialogs | Contractor/customer/painter destination checks and keyboard focus restoration passed |

The Delete employee control removes the employee from the active list; it does not permanently erase the login or financial history. The original physical-delete API was not changed or called by this UI.

Attendance uses one atomic backend request for the selected days. Validation runs before replacements; duplicate dates are removed and any write failure rolls back all selected days. Changing the month clears the unsaved date selection. Failed saves retain the selected dates and entered status, hours and note.

Wage amounts, payable days, bonuses, balances and Work Order prices continue to come from existing backend calculations. No new pricing engine, discount controls, leave models or database migrations were introduced. Leave means the existing attendance leave record; a separate leave application/approval or leave-balance workflow was not added.

## Exact application files changed

Employee UI and attendance:

- `frontend/src/pages/InHouseApplicators.jsx`
- `frontend/src/pages/InHouseEmployeeCreate.jsx`
- `frontend/src/pages/InHouseEmployeeDetail.jsx`
- `frontend/src/pages/InHouseEarnings.jsx`
- `frontend/src/components/EmployeeQuickActions.jsx` — new
- `frontend/src/components/AttendanceDateSelection.jsx` — new
- `frontend/src/components/EmployeeWages.jsx` — new
- `frontend/src/components/employee-workspace.css` — new
- `frontend/src/utils/employeeAttendance.js` — new
- `backend/jobs/views.py`

Contractor tables and consistent profile viewing/sharing:

- `frontend/src/pages/ContractorNetwork.jsx`
- `frontend/src/pages/contractor-network.css`
- `frontend/src/pages/CustomerConnections.jsx`
- `frontend/src/pages/PublicContractorProfile.jsx` — new
- `frontend/src/components/ContractorNetworkProfile.jsx`
- `frontend/src/components/ContractorProfileAdapter.jsx`
- `frontend/src/components/ContractorProfileView.css`
- `frontend/src/components/ContractorConnectSearch.jsx`
- `frontend/src/components/ContractorInvitation.jsx`
- `frontend/src/utils/contractorProfileLink.js` — new
- `frontend/src/utils/contractorPublicProfile.js`
- `frontend/src/App.jsx`
- `backend/accounts/views.py`

Work Order navigation, popup and floating actions:

- `frontend/src/pages/SubcontractWorkOrders.jsx`
- `frontend/src/components/CreateSubcontractOffer.jsx`
- `frontend/src/components/offer-work-wizard.css`
- `frontend/src/components/WorkOrderNetworkTabs.jsx` — new
- `frontend/src/components/MobileDashboardShortcuts.jsx`
- `frontend/src/components/FloatingQuickActions.jsx` — new
- `frontend/src/components/floating-quick-actions.css` — new
- `frontend/src/config/navigation.js`
- `frontend/src/layouts/DashboardLayout.jsx`

32 application files in total. The separate `mobile/` application was not changed in this task.

QA files added or updated:

- `backend/jobs/test_employee_workflow.py`
- `backend/accounts/test_profile_format_routes.py`
- `backend/qa/employee_network_verification.py`
- `backend/qa/work_order_offer_wizard_verification.py`
- `frontend/src/utils/employeeAttendance.test.mjs`
- `frontend/src/utils/contractorProfileLink.test.mjs`

## Compatibility

The existing single-day attendance request and response remain supported. The optional batch request uses `dates: [YYYY-MM-DD, ...]` and returns `{results: [...]}`. Batch attendance is restricted to the verified issuing contractor. Painter self-check-in remains restricted to today, Present and an assigned site. Ownership and employee financial permissions remain enforced by the existing backend.

Public contractor profile links now use `/contractor-profile/:bharathId`. Existing verified contractor QR/verification URLs redirect browser requests accepting HTML to this shared frontend route. Data clients requesting `application/json` retain the original escaped HTML presentation payload; the frontend reader explicitly uses that Accept header. Responses vary by Accept. Unverified/suspended profiles do not redirect to a verified presentation. Existing PDF endpoints and QR records are preserved.

Deploy the frontend containing the new public route before enabling the backend redirect. No deployment was performed here. Existing quotation records, accepted agreements, customer relationships and financial APIs were not modified.

## Executed verification

| Check | Result | Evidence |
| --- | --- | --- |
| Frontend utilities and existing grouping tests: `node --test frontend/src/utils/*.test.mjs frontend/src/preview/quotationGrouping/model.test.js` | 118 passed, 0 failed | `docs/previews/employee-network-frontend-tests.log` |
| Employee/jobs and account profile suites | 32 passed, 0 failed | `docs/previews/employee-network-backend-final.log` |
| Existing Work Order margin, allocation and core API suites | 58 passed, 0 failed | `docs/previews/employee-network-workorder-backend.log` |
| Final combined backend regression run | 90 passed, 0 failed; process exit 0 | `docs/previews/employee-network-backend-combined.log` |
| Native Playwright employee/network/navigation/role flow | Passed; 85 screenshots; no page errors or unexpected API failures | `docs/previews/employee-network-browser.log`, `docs/previews/employee-network/results.json` |
| Native Playwright owner profile | Passed; 5 screenshots and canonical profile-share link | `docs/previews/employee-network-owner-browser.log`, `docs/previews/employee-network/owner-results.json` |
| Native Playwright existing full two-vendor Work Order flow | Passed; 45 screenshots, one explicit atomic save, two Drafts and restored margin/GST | `docs/previews/employee-network-workorder-browser.log`, `docs/previews/work-order-compact-popup/results.json` |
| Frontend production build | Passed | `docs/previews/employee-network-build.log` |
| Focused lint for changed employee/network/action components | Passed without warnings | `docs/previews/employee-network-focused-lint.log` |
| Entire frontend lint | No errors; 26 existing warnings | `docs/previews/employee-network-lint.log` |

Backend suites exercised:

`jobs.test_employee_workflow`, `jobs.tests`, `accounts.test_profile_format_routes`, `accounts.test_public_profile_presentation`, `accounts.test_profile_business_presentation`, `accounts.test_contractor_directory`, `accounts.test_profile_dashboard`, `accounts.test_profile_pdf_layout`, `outsourcing.test_margins`, `outsourcing.test_offer_wizard`, `outsourcing.tests`.

All browser mutation requests were routed to isolated temporary Django test databases with temporary profile media. SQLite WAL was used for concurrent browser requests. No saved production employee/customer/quotation records were used or changed.

Initial runs exposed a missing test staticfiles font manifest entry and a Work Order browser save error. The browser save passed after using test static storage; the QA runner now supplies that storage, isolated media and complete contractor profile fixtures. Exact-match select/link locators, the owner's actual `/profile` route and a save-completion timing assertion were also corrected. Final runs above passed; the unsuccessful diagnostic runs are not counted as passes.

## Screenshots and practical limits

Screens were captured at **360, 390, 430, 768 and 1440px** and checked for document overflow; Work Order dialogs were also checked for internal overflow. Representative captures were visually inspected across these sizes. Narrow profile headers/service tiles and contractor contact controls were corrected after screenshot inspection.

- [Employee table, 360px](previews/employee-network/employee-list-360.png)
- [Employee detail, 390px](previews/employee-network/employee-details-390.png)
- [Attendance checkboxes, 430px](previews/employee-network/attendance-selection-430.png)
- [Subcontractor table, 360px](previews/employee-network/contractor-network-360.png)
- [Incoming requests, 390px](previews/employee-network/network-requests-390.png)
- [Shared network profile, 360px](previews/employee-network/network-profile-360.png)
- [Owner profile, 1440px](previews/employee-network/owner-contractor-profile-1440.png)
- [Floating quick actions, 360px](previews/employee-network/contractor-floating-actions-360.png)
- [Create Work Order popup, 360px](previews/employee-network/work-order-popup-360.png)
- [Work Order margin editor, 360px](previews/work-order-compact-popup/margins-360.png)
- [Saved independent Drafts, 1440px](previews/work-order-compact-popup/saved-drafts-1440.png)

No unresolved failure remains in the executed checks. Physical-device keyboards, native phone/WhatsApp delivery, operating-system share choosers, and profile PNG export were not re-executed. Clipboard profile sharing and browser rendering were verified. This was a focused regression run, not a complete application audit or production static-asset/deployment verification.
