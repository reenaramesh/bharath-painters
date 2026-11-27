# Application Analytics Phase 2 completion report

Implemented and verified on 27 October 2026. Initial verification used isolated databases. Following the user's report of missing data, analytics migrations were also applied to the actual local development database after a verified backup; real browser activity was confirmed there. See analytics-local-activation-2026-10-27.md. Existing business records were preserved, no hosted environment was changed, and Phase 3 has not been started.

## Phase 1 prerequisites

The actual models, migrations, authenticated collector, effective roles, permissions, reports and route taxonomy were inspected first. A new disposable PostgreSQL 18.4 cluster passed the full historical migration rehearsal and all 13 Phase 1 analytics tests. SQLite analytics/auth regressions passed 34 tests; the original collector passed seven. A fresh browser login → Dashboard → Customers → scroll milestones → Properties journey recorded one session, three module visits, three screen views and 15,009 ms engagement. Admin reports showed these real records; an ordinary account received 403. No prerequisite was assumed from an earlier report.

## Working Phase 2 features

- Admin → Application Analytics retains the existing dashboard design, overview and rankings. User Analytics provides Bharath ID search, a paginated activity-user table, sessions, exact engagement by screen and a chronological timeline with login, navigation, feature actions, workflow outcomes, scroll milestones, sanitized errors and session endings.
- Journey exploration provides observed transitions, exits and completed actions. A selected session adds a chronological screen/action path. The diagram shows the 16 busiest transitions, with its equivalent table; traversal is capped at 200 sessions/20,000 events and reports truncation explicitly.
- Module detail URLs at `/application-analytics/modules/:moduleId` show unique visitors, opens, screen views, total/average engagement, eligible exit/completion rates, observed/inferred abandonment, errors, ranked screens/features, scroll distribution and device usage. Rates without a denominator display a dash.
- Applied dates, role, user, module, device and session scope the reports. Today, seven/thirty days and custom ranges remain supported. Recharts engagement/device/scroll charts have tabular equivalents. Phone views use correctly labeled activity cards and stacked paths, with native controls, focus styles, loading/retry/empty states and pagination.
- Bounded CSV exports for users, modules, features and individual timelines open in Excel. Exports escape spreadsheet formulas, disclose the 5,000-row limit/truncation, and use the current filters. Cross-origin response headers expose export coverage markers.

## Actual workflow instrumentation

The static catalog contains 28 actions mapped to existing screens/handlers. Successful allowlisted API responses capture measurement opening/add/submit, quotation creation/draft/send/PDF, job browsing/applications/posts/acceptance, work-order creation/assignments, assigned work/progress/earnings, shared properties, accepted shares/quotations, reviews, service requests, attendance/check-in and photo uploads. Explicit UI hooks cover local job-detail opening and successful quotation link-copy/native sharing. A copy of customer login credentials is excluded from sharing telemetry. Native sharing is a handoff, not proof of delivery; PDF means a successful generation response, not proof of a filesystem save.

Ambiguous accept/reject endpoints record only positive acceptance response actions; rejected/revised requests do not create false acceptance workflows. No nonexistent Verify Professional or Accept Assignment workflow was invented. Existing assignment progress and property-share responses are tracked under their real meanings. Public invitation-token/auth screens remain excluded from route tracking.

## Collection, roles and session rules

The additive event context uses random visit/workflow UUIDs, sequence, static action, canonical previous screen, fixed reason and error classes. It accepts no arbitrary metadata. Client batches remain capped at 50 events, queue at 100, normal sends every 15 seconds with bounded retry and UUID deduplication. Input listeners renew interaction timestamps only; they never inspect or transmit values. Background/idle engagement is excluded, with a 30-second active-use cutoff. Initial deep-link GET actions are captured safely when the collector becomes ready before the response; late responses from another visit/account are discarded.

Successful login starts a new session. Thirty minutes without interaction ends it; subsequent activity starts another. Reload/page exit closes a visit while preserving the session. Explicit logout ends a session. Missing endings become clearly labeled inferred inactivity timeouts after 30 minutes. Foreground-initiated requests may finish while hidden without losing their valid completion or adding hidden engagement.

Creation routes or supported mutation attempts start workflows. Successful responses complete them; departure/logout/timeout abandons unfinished attempts. A started attempt without a terminal event is inferred abandoned only when its session has ended/timed out. Terminal lookup spans the same retained session/workflow/action even across midnight or role-filter boundaries, preventing false abandonment in a start-day report.

The application has one stored account role and no active role switch. EMPLOYEE is derived on the server from an active IN_HOUSE membership on a PAINTER account. Multiple memberships are shown in the admin profile and never multiply events. Membership changes are resolved when a batch is received, matching the existing role model; no employer-specific browsing attribution or historical role reconstruction is claimed.

## Security, retention and performance

Every report/search/behaviour/export endpoint independently requires authenticated account-role ADMIN. Staff status alone grants no access. Session/account/device ownership and static action/module/effective-role combinations are enforced server-side. Extra fields, raw URLs, record IDs, passwords, OTPs, form contents, private messages and error text cannot enter event payloads. Errors use fixed categories such as validation, permission, conflict, network or server. JSON reports and CSV are private/no-store.

Report/search/export access is recorded in `AnalyticsReportAccess` with parsed filters. The existing `cleanup_application_analytics` command now retains access audits under the same configurable 90-day default as raw analytics, daily aggregates and inactive sessions. Schedule this command daily in the deployment environment.

Migration `0002_analyticsreportaccess_analyticsevent_action_and_more.py` is additive: optional event context, session ending fields, report-access auditing, and session/order/screen/action/workflow indexes. Old events and clients remain readable. Exact module metrics use database aggregates and correlated indexed workflow lookups; daily totals continue to serve ordinary overview reports. Session/device filters use exact raw-event aggregates. Individual timelines are 100 events/page, users/sessions 20/page, dates at most 90 days. Production-scale sustained load has not been benchmarked.

## Verification and actual capture evidence

| Check | Result |
| --- | --- |
| Final PostgreSQL 18.4 full migration rehearsal, including 0002 | PASS in a separate loopback cluster; existing service untouched |
| Final PostgreSQL analytics tests | 33 PASS |
| SQLite analytics/auth/employee-account/property-contact regressions | 87 run: 86 PASS, one PostgreSQL-only test skipped |
| Frontend analytics/auth/session/quotation/handoff tests | 79 PASS |
| Contract TypeScript check, targeted Oxlint, production build | PASS |
| Migration/model drift check | No changes detected |
| Real browser four-journey verification | PASS, zero seeded analytics |
| Admin UI/session/filter/export/empty/error recovery | PASS |
| Responsive checks | No document overflow at 360/390/430/768/1440 px; inspected desktop and phone screenshots |
| Scoped accessibility | Axe 4.10.3: zero violations in module detail at 1440/390px and Journey exploration at 390px; keyboard focus checks passed; manual screen-reader pass not performed |
| Independent spec, quality and security review | No remaining material findings after fixes |

The final clean four-journey run recorded **99 actual browser events through 10 successful ingestion requests**, all HTTP 201, with no uncaught browser errors. Disposable business fixtures were synthetic, but every reported analytics event came from real browser use of the application; no events or usage totals were seeded or fabricated.

| Real journey | Persisted result | Observed features |
| --- | --- | --- |
| Contractor → Measurements → quotation builder → Save Draft | New quotation DRAFT, HTTP 201 | measurement_opened, quotation_created, draft_saved |
| Freelance painter → Available Jobs → detail → apply | Job application APPLIED, HTTP 201 | job_browsed, job_details_opened, job_applied |
| Customer → genuinely shared property → reload | Secondary VIEW_ONLY contact authorized | shared_property_opened once per distinct visit, twice total |
| Employee → Attendance → assigned-site check-in | Attendance PRESENT/PENDING, HTTP 201 | attendance_opened, check_in_submitted |

All four accounts were inspected through admin User Analytics and independently scoped reports. Non-admin report/behaviour requests returned 403. Payload checks excluded credentials, mobile numbers, property text and application-message contents. Attendance remains pending approval; no approved wages were claimed.

Supplementary real browser checks also recorded one unsaved draft abandonment, an explicit logout ending and a mobile attendance visit; these are additional to the 99-event clean-run snapshot. Admin UI verification downloaded actual timeline CSV, selected a session, opened module URLs, exercised a real empty device filter and recovered from an intentionally aborted report request. Evidence: `qa/application-analytics-phase2/{result,ui-result,lifecycle-result,accessibility-result}.json`, CSV, screenshots and `verification.md`. Test/build logs are in ignored `output/analytics-phase2-*.txt`.

## Changed files

- Backend analytics: `models.py`, `serializers.py`, `ingestion.py`, `reporting.py`, `views.py`, `urls.py`, `taxonomy.py`, retention command; new `actions.json`, `filters.py`, `behavior.py`, `test_behavior.py` and migration `0002_analyticsreportaccess_analyticsevent_action_and_more.py` under `backend/application_analytics`.
- `backend/config/settings.py`: exposed CSV response headers for cross-origin frontends.
- Frontend collection: `frontend/src/analytics/{ActivityTracking.jsx,collector.js,collector.test.mjs}`; new `{actions.json,features.js,apiActivity.js,apiActivity.test.mjs,presentation.js,presentation.test.mjs}`.
- Frontend reports: `frontend/src/pages/{ApplicationAnalytics.jsx,application-analytics.css}`; new `frontend/src/components/analytics/{BehaviorAnalytics,BehaviorTables,JourneyExplorer,ModuleDetails,EngagementChart}.jsx`.
- Integration: `frontend/src/{App.jsx,api/client.js,context/AuthContext.jsx,pages/Jobs.jsx,pages/QuotationDetail.jsx}`.
- QA: `backend/qa/analytics_phase2_browser_server.py`; `qa/application_analytics_phase2_{check,ui_check,lifecycle_check,accessibility_check}.py`; evidence directory.
- Documentation: Phase 2 design, plan and this report. Unrelated existing working-tree changes were preserved; nothing was committed or deployed automatically.

## Remaining limits and next steps

No blocking implementation issue remains in the verified scope. Analytics is best-effort telemetry: abrupt closure/offline retry exhaustion can lose events; missing outcomes are labeled inferred rather than asserted as fact. Older Phase 1 records have no feature/visit context and are not retroactively enriched. Journey exploration is intentionally bounded; production concurrency/load and a manual screen-reader review remain unverified. No standalone XLSX writer was added; CSV is the practical Excel-compatible export.

The actual local development database is now migrated and collecting real events. Hosted deployment next steps are to deploy backend first, apply `python manage.py migrate application_analytics` to that environment, deploy the frontend with its actual public API URL, and schedule `python manage.py cleanup_application_analytics` daily. The test build used a process-only synthetic HTTPS API URL and changed no environment file. Perform a production smoke check with authorized accounts and observe throttles/report latency at real volume. Phase 3 remains deferred.

Reproduce tests with the existing virtual environment:

```powershell
backend\venv\Scripts\python.exe backend\qa\auth_email_tests.py application_analytics.tests application_analytics.test_behavior accounts.test_auth_audit accounts.test_auth_throttles jobs.test_employee_account_links quotations.test_property_contacts
backend\venv\Scripts\python.exe backend\qa\auth_postgres_tests.py application_analytics.tests application_analytics.test_behavior
# In frontend:
node --test src/analytics/*.test.mjs src/pages/auth-flows.test.mjs src/api/refreshedSession.test.mjs src/utils/unifiedQuotation.test.mjs src/utils/versionedQuotation.test.mjs src/utils/salesHandoffs.integration.test.mjs
npm.cmd run typecheck:contracts
```

For browser checks, run the disposable Phase 2 server on 18017 and Vite on 5179 with VITE_BACKEND_PROXY_TARGET=http://127.0.0.1:18017. Run the four-journey script first against a fresh fixture, followed by UI, lifecycle and accessibility checks. The fixture must be restarted before repeating business mutations; analytics records are never preloaded.
