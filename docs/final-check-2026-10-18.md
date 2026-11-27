# Bharath Apps final check — 18 October 2026

Assessment: **application signoff remains open**. The web application has broad implemented module coverage; native feature parity and release verification are incomplete.

This review checks the current working tree, existing module inventory, fresh automated checks, and selected real browser workflows. It does not certify the running business PostgreSQL database or a deployed release. Tests use a new disposable PostgreSQL cluster on loopback, separate from business data. No business migration, historical reconciliation, commit, push, or deployment is part of this check.

## Testing results

Fresh logs are in `output/final-check-2026-10-18/`. All checks listed below have finished. Initial failures and focused retests are retained separately.

| Check | Result | Evidence |
|---|---|---|
| Web utility/config/API/page tests | 200 passed; zero failures/skips | `frontend-tests.log` |
| Web TypeScript contract tests | 8 passed; zero failures/skips | `frontend-contracts.log` |
| Web typecheck | Passed; limited to files in `frontend/tsconfig.contracts.json`, not every React page | `frontend-typecheck.log` |
| Web lint | Exit 0; warnings remain | `frontend-lint.log` |
| Web production build | Passed | `frontend-build.log` |
| Native unit tests | 56 passed; zero failures/skips | `mobile-tests.log` |
| Native TypeScript | Passed | `mobile-typecheck.log` |
| Six Django apps on disposable PostgreSQL | 704 executed in 870.968s: 703 passed, one schema-recovery test error; full run is not green | `backend-tests.log` |
| Corrected employee schema-recovery test | 1 passed, 51.605s; original failure retained; entire 704-case suite was not rerun after this test-only correction | `backend-schema-retest.log` |
| Complete API journey tests | 4 passed, 11.139s; separate from six-app discovery | `api-journeys.log` |
| Authentication with configured password hashing | 15 passed, 82.809s | `auth-normal-hashing.log` |
| Real React/Django/PostgreSQL browser workflows | Three selected journeys verified across the original run and focused rerun; initial failures retained | `browser-workflows.log`, `browser-workforce-final.log` |
| Public auth browser forms/layouts with intercepted API responses | Passed: four pages at eight widths; login/support error retention and retry | `public-auth-browser-retry.log` |
| Android JavaScript/Hermes export | Passed; an export is not an installed APK | `mobile-android-export.log` |

The six-app runner uses a test-only fast password hasher. The separate authentication run uses the configured hashers. Unit tests and successful builds do not establish complete user acceptance, all-role browser coverage, or native device behavior.

The original public-auth browser invocation timed out during initial login navigation at its 12-second limit. A diagnostic loaded the login page in 12.56 seconds, with HTTP 200, no failed requests, and no page errors. A separate retry retains the original workflow assertions and intercepted API responses, increases the timeout to 30 seconds, and passes. Both the original failure and retry evidence are retained. The retry does not prove real registration, recovery, or support delivery.

The original workforce browser run successfully accepted/started a Painter assignment, submitted pending attendance, and approved its earning through the Contractor UI. It then timed out looking for `#employee-wages` while still on `?section=attendance`. Current source deliberately renders wages on the separate wages view. The QA script now navigates to `?section=wages` before using the unchanged wage-payment form, amount/ledger assertions and project-completion assertions. The original script, failure log and partial result are retained in the evidence directory. No application behavior was changed for this correction.

The first focused retry passed earning approval and wage payment, then timed out waiting for global `networkidle` after returning to Painter assignments. The signed-in pages poll notifications. That step now waits for the required visible Complete button; it preserves the click and final database assertions. The final focused workforce run passes in 85.046s, including Painter completion and automatic parent project completion. The earlier network-idle failure is retained in `browser-workforce-retry.log` and `browser-workforce-networkidle.json`. These are three verified browser journeys across separate invocations, not a claim that the original three-test invocation was green.

The passing API journey cases cover customer/project/attendance/invoice/payment/source retries; subcontract assignment/review and separate billing; and preservation of two forms of legacy source allocations. Selected browser journeys include real isolated PostgreSQL persistence checks and responsive captures at 360, 390, 430, 768 and 1440 pixels. Public auth layout checks use 320, 375, 390, 428, 768, 1024, 1280 and 1440 pixels and intercepted APIs.

The full backend run's sole error is `EmployeeSchemaRegressionTests.test_employee_directory_missing_phase2_column_and_migrated_schema`. Its recovery fixture restored `jobs.0036`, but the current model also needs `jobs.0037_employee_custom_fields_and_history`; the employee-directory query therefore selected a missing `custom_fields` column. The test target is updated to `0037`, preserving its deliberately old-schema failure assertion and subsequent directory/detail/attendance checks. The corrected test passes in 51.605s on the disposable PostgreSQL database. This finding reinforces code/schema deployment compatibility; it does not establish that the target business database lacks this migration. The original full-run result remains 703 passes/one error; a new all-green 704-case invocation is not claimed.

## Module flows and gaps

The existing master inventory maps 42 business modules. The groups below cover that inventory. “Implemented” describes connected source and available automated coverage; it does not claim every interaction was rerun in a browser today. See [the master audit](application-audit.md) for individual module routes, models, historical findings, and earlier evidence.

| Module group | Available flow | Outstanding work or evidence |
|---|---|---|
| Identity, registration, login, recovery | Web registration, consent, account activation, login/refresh, password and recovery flows; native login | Native registration/recovery screens and real external OTP/email delivery verification |
| Profiles, directories, verification, portfolios and reviews | Connected web business/public profiles, directories, portfolio and customer reviews | Complete browser/device verification; native parity is partial |
| Customers, connections, leads, followups, tasks and site visits | Web CRM/consent flows; native customer list/create, customer/property handoff, lead reads | Native lead/site-visit creation and full customer connection management; complete CRM browser journey |
| Properties, sharing and measurement access | Web property/contact/invitation/access flows; native property creation and measurement navigation | Native property-sharing/invitation/access-management actions; full browser sharing journey |
| Measurements | Web records, rooms, surfaces, openings/deductions, versions, PDFs; native room/surface entry | Native opening/deduction editor; target schema verification; offline measurement replay stays default-off |
| Quotations | Web manual/measured/grouped drafts, revisions, submission, customer decisions, PDFs; native manual and measured draft creation | Native edit/send/customer decision/PDF sharing parity; full browser measurement → quotation → customer acceptance journey |
| Masters, service requests, scope changes | Web master/service request/work-change/project-scope flows | Complete positive/negative role-operation and browser coverage; native parity incomplete |
| Hiring, applications, availability and bookings | Web hiring/booking/application flows; native Painter applications/booking responses and contractor assignment of hiring outcomes | Full browser hiring → assignment → completion journey; native contractor hiring creation and management parity |
| Schedules, reschedules and assignments | Web schedule acceptance, changes, rescheduling, work progress; native assign/start/complete and Painter progress | Complete schedule-change/reschedule browser journey; native schedule creation/rescheduling parity |
| Employee activation, attendance, earnings and ledger | Web employee identity/activation, attendance review/correction, payroll and wage records; native attendance and Painter employment/earnings | Full payroll browser write journey and real-device identity/attendance verification; historical overlap requires target-data review |
| Photos, reviews and reporting | Connected web upload/review/reporting flows; native Painter photo upload and viewing | Device camera/gallery permissions and real storage delivery; complete reporting/approval browser verification |
| Customer invoices, receipts and project revenue | Web invoice/payment/receipt/project-account flows; native invoice/balance reads | Native invoice/payment writes; historical reconciliation; full browser financial lifecycle |
| Contractor network and subcontract work | Web offers, acceptance, assignment, completion approval, invoice/payment/wage flows; native work-order list/detail | Native subcontract write workflows; complete subcontract billing browser lifecycle; unresolved historical scope links |
| Messages, colour comparison, notifications and call inbox | Web connected communication tools/contact capture; native read/send text messages | Attachment/colour/native parity; real push delivery and Android call/share integration verification |
| Subscription plans, billing, advertisements and entitlements | Existing web administrative/commercial flows and API tests | Full browser entitlement/billing lifecycle; no production payment-provider certification |
| Support, administration, activity history and menu visibility | Connected web Admin/Support tools, tickets, exports and role menu settings | Exhaustive role-operation matrix; Customer/Admin/Support native workspaces are placeholders |

## Release gates still open

1. **Target PostgreSQL readiness.** Identify and inspect the intended running/deployment database, verify backup and restore rehearsal, and validate the current migration plan on a restored staging copy. The prior local SQLite findings are not evidence of the business PostgreSQL target. This review does not assert target migrations are absent or present.
2. **Historical accounting and linkage decisions.** The master audit reports invoice 5 paid-summary versus ledger difference of 1,000.00; 12 unlinked subcontract scopes; 11 legacy payment allocation matches without exact stored source links; and assignment 41 without a completion timestamp. These are prior local-snapshot findings, not freshly established PostgreSQL findings. Revalidate on the target and obtain accounting/ownership decisions before changing history.
3. **Complete browser acceptance coverage.** Selected real browser segments and whole API journeys leave gaps: measurement/quotation/customer acceptance, hiring, payroll writes, subcontract billing, property-sharing, and an exhaustive positive/negative role-operation matrix.
4. **Native acceptance testing.** Install on an Android device/emulator; test airplane mode/reconnect, process death/restart and actual Expo SQLite persistence, account switching, hardware Back, keyboard resize, camera/gallery permissions, accessibility, deep links and call/share handoff. No device result is claimed by an export.
5. **Offline measurement activation.** The source still gates replay using `EXPO_PUBLIC_OFFLINE_MEASUREMENTS_ENABLED`. Server atomic revision checks and client revision/dependency handling now exist; the older Phase 4 report's statement that protection is only a client preflight is superseded by current code. Activation and real-device replay remain unverified. Conflict handling provides review/discard/re-entry, not in-place payload merge.
6. **Documentation consistency.** `mobile/README.md`, `mobile/docs/VERIFICATION.md`, and `mobile/docs/CONTRACTOR_MODULES.md` contain older “Home only”/unimplemented-flow descriptions. Current source has native customer/property creation, manual/measured quotation drafts, assignments/progress, attendance, messaging and Painter screens. Treat those earlier documents as historical checkpoints, not the current feature matrix.

## Changes made during this check

- Updated the employee schema test's recovery migration target from `0036` to `0037`.
- Updated the workforce browser test to visit the separate wages view and wait for the required completion action instead of global network quiet.
- Added this checkpoint and linked it from the master audit. Saved original scripts, initial failures, diagnostics, results and focused retest logs under `output/final-check-2026-10-18/`.
- No application runtime behavior, financial formula, business data or deployment was changed. The disposable PostgreSQL cluster was stopped after testing.

Do not mark the entire application complete from a test total. The practical next milestone is target-database staging validation followed by the missing cross-role browser journeys and Android device acceptance. Obtain a clean full-suite invocation on the release candidate as part of that signoff.
