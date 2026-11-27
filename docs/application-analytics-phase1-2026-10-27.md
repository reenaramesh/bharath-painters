# Application Analytics — Phase 1 delivery

Implemented locally on 27 October 2026. Phase 2 was subsequently implemented and is documented in application-analytics-phase2-2026-10-27.md. This is a verified local implementation, not a claim of production deployment or production load readiness.

## Working features

Admin navigation now includes Application Analytics at `/application-analytics`, within the existing authenticated dashboard shell. Overview provides distinct active accounts, sessions, engaged time, module entries, role usage, usage trends and top modules using real records. Module ranking includes zero-use registered modules and sorts by visits or engagement. Bharath ID lookup opens account-scoped module totals, scroll milestones and the most recent 100 events.

Filters support today, the last 7/30 calendar days, custom dates, role and module. A selected user applies to every report section until cleared. Reports have explicit loading, error/retry and empty states. Recharts is loaded with the admin page; its React peer is matched with `react-is` 19.2.8. Existing business screens and their API contracts remain in place.

## Audit and integration

The frontend uses React 19.2.8, React Router, Axios, Lucide and an existing dashboard design system. Reused PageHeader, StatCard and LoadingState; inherited dashboard typography, color variables and layout. Added native labeled controls, semantic tables, keyboard focus styles, chart data tables, touch targets and static charts without animation.

The backend uses Django REST Framework, JWT and configurable PostgreSQL/SQLite connections. `BharathUser` stores one account role and a unique optional Bharath ID. Employee is an analytics role derived from an active `ContractorApplicatorTeam` IN_HOUSE membership on a PAINTER account. Multiple matching memberships do not duplicate activity. This does not introduce role switching or select a specific contractor membership. Changes in employment context during a period can place one account in multiple role rows; overall users are still distinct accounts.

Existing `quotations.ActivityLog` remains the operational audit log. Analytics requests are excluded from its middleware to avoid generating an audit entry for every tracking batch. Existing authentication, business actions and report endpoints retain their contracts. The working tree had extensive pre-existing changes; they were preserved.

The audited screen taxonomy contains 86 authenticated route templates, generated from actual App routes and navigation entries/aliases by `tools/analytics_taxonomy.py`. It excludes public auth, share/activation, preview and analytics routes. The two checked-in taxonomy JSON files must match; an automated test checks parity and alias grouping. Dynamic IDs and query contents are never sent. Navigation aliases such as `/applicator` and `/work-reschedules` share their existing module IDs.

## Collection and storage

Models: AnalyticsSession (UUID, authenticated account, device, timestamps, cumulative duration); AnalyticsEvent (UUID, session, derived role, canonical module/screen, event kind, milestone/duration and time); DailyModuleUsage (unique account/date/role/module with visits, screen views and duration). The additive initial migration creates only analytics tables, indexes and constraints; it does not backfill business records.

Events: `session_started`, `module_opened`, `screen_viewed`, `engagement`, `scroll`. Session identity is scoped to an account and browser tab. A successful login resets the analytics session; it also restarts after 30 minutes without interaction. Admin/support use is excluded from collection. Repeated visits to the same pathname do not generate duplicate views. Changing records on one screen generates a screen view; module entries count transitions into a different module.

Visible foreground engagement stops 30 seconds after the last interaction. Hidden time is excluded; engagement is capped and split into increments of at most 15 seconds. Input listeners only renew an activity timestamp and never capture values or emit an event per keystroke/movement. Scroll uses animation-frame scheduling and records 25/50/75/100% once per screen visit, measured against scrollable content distance. Sidebar/header scrolling is excluded.

Normally sends every 15 seconds, at most 50 events/request, with a memory queue capped at 100. Retries preserve event UUIDs, use bounded backoff and stop after three failures. Permanent invalid batches are dropped. Normal sends use existing JWT refresh with account ownership guards. Logout starts a best-effort keepalive send before credentials clear. No analytics exception blocks business navigation. Closing a page with an unusually large offline backlog can lose events beyond the one shutdown batch; this is intentionally best-effort telemetry, not a financial/audit ledger.

The server accepts at most 64 KiB and 50 events per batch, with 12 requests/minute per account. It rejects unknown fields, event names, screen/module pairs, milestones, durations, stale/future timestamps and session/account collisions. Account identity and effective role come from authenticated server state, not event metadata. Transactions, event UUID uniqueness and grouped daily updates prevent duplicate totals on retry. Engagement is also bounded by session elapsed time. Client engagement is usage telemetry, not cryptographically verified proof of work.

## API contract

All paths are beneath `/api/application-analytics/` and use existing Bearer JWT authentication.

| Endpoint | Access | Behavior |
|---|---|---|
| POST `events/` | Authenticated tracked roles | Atomic batch ingestion; returns 201 with number of newly accepted events. Replays return accepted=0. |
| GET `report/` | Account role ADMIN only | Overview, rankings, role totals, trend, scroll and optionally individual timeline. |
| GET `users/?q=...` | Account role ADMIN only | Bharath ID substring lookup, minimum 2 characters, maximum 20 results. Returns only ID, Bharath ID and stored role. |

Batch shape: `session_id` UUID, `device` mobile/tablet/desktop, `events` array. Each event requires `id` UUID, `kind`, `module`, `screen`; `occurred_at` is an optional ISO timestamp, bounded to the preceding 24 hours and at most one minute ahead. Engagement alone requires `duration_ms` (1–15000); scroll alone requires `milestone` (25/50/75/100). Extra fields are rejected. Without `occurred_at`, the server uses receipt time.

Report query parameters: `start`, `end` as YYYY-MM-DD, `role` CONTRACTOR/PAINTER/CUSTOMER/EMPLOYEE, `module` from the taxonomy, `user` as authorized account ID. Empty filters mean all. Dates default to the last seven days, are inclusive in Asia/Kolkata, and must form an ordered range of at most 90 days ending no later than today. Report/search requests are limited to 60/minute per admin. The individual timeline returns the most recent 100 matching events. Non-admin users cannot access any reports or lookup results, including their own report through these admin APIs.

## Calculations and privacy

- Active users: distinct authenticated accounts with matching events in the selected period.
- Sessions: distinct session UUIDs with matching events, including sessions spanning a period boundary.
- Engaged time: sum of matching foreground duration increments.
- Module views/visits: count of module_opened events; screen views: count of screen_viewed events.
- Module/role users: distinct accounts in the matching daily rows across the whole period, not a sum of daily users.
- Scroll: milestone events grouped by canonical screen and milestone, with distinct user counts.
- Rankings: visits descending by default, then duration, then module ID; zero-use registered modules remain visible. This is usage ranking, not feature adoption or eligibility analysis.

No passwords, OTPs, form contents, error text, DOM text, raw URL/query strings or business record IDs are accepted in events. Account/Bharath ID are resolved through the existing user relation rather than copied to arbitrary metadata. User deletion cascades through all analytics tables. Daily `cleanup_application_analytics` removes expired raw events, daily aggregates and inactive sessions. Retention defaults to 90 days and is configurable using APPLICATION_ANALYTICS_RETENTION_DAYS (1–365).

## Verification results

| Check | Result |
|---|---|
| PostgreSQL 18.4 full migration rehearsal | PASS in a new loopback-only cluster, including the analytics initial migration. Existing database/service untouched. |
| PostgreSQL analytics suite | 13 tests PASS; repeated after aggregate update grouping. |
| SQLite analytics + auth audit/throttle regressions | 34 tests PASS. |
| Frontend collector suite | 7 tests PASS: canonical routes, taxonomy parity/aliases, foreground/idle visibility, inactivity renewal, scroll deduplication, bounded retry queue and input-event suppression. |
| Frontend production build | PASS with explicit build-only VITE_API_URL. Analytics/Recharts page is a lazy chunk, about 389 kB raw / 111 kB gzip. |
| Contract TypeScript check and targeted Oxlint | PASS. |
| Migration/model drift | PASS: no changes detected for application_analytics. |
| Real browser journey | PASS against real React, Django and disposable SQLite storage; zero preloaded analytics records, no API interception or invented usage totals. |
| Real JWT recovery/logout regression | PASS: 401, refresh 200, retry 201 with identical event IDs; final logout batch 201. Browser visibility is controlled for the failure test to flush before unrelated notification polls. |
| Responsive check | PASS at 360, 390, 430, 768 and 1440 pixels; no document horizontal overflow. Desktop/mobile screenshots inspected. |

The verified journey used the existing login form, dashboard and navigation: Login → Dashboard → Customers → scroll to 25/50/75/100% → Properties → admin Analytics → individual Bharath ID report. The report showed one active account, one session, three module visits, three screen views and 15,007 ms engaged time in the captured interval. Each scroll milestone appeared exactly once. The journey used one successful ingestion request and produced no browser page errors. Normal-user report access returned 403. The initial empty state and empty role filter were verified too.

Evidence: `qa/application-analytics/result.json`, `auth-result.json`, `empty-desktop.png`, `individual-desktop.png`, and `overview-{360,390,430,768,1440}.png`. QA business accounts/customer records are synthetic and confined to a disposable database; all reported analytics events came from actual browser activity. They are not shipped as production data.

Reproduce with the existing backend virtual environment:

```powershell
backend\venv\Scripts\python.exe backend\qa\auth_email_tests.py application_analytics.tests accounts.test_auth_audit accounts.test_auth_throttles
backend\venv\Scripts\python.exe backend\qa\auth_postgres_tests.py application_analytics.tests
node --test frontend/src/analytics/collector.test.mjs
```

For browser QA, start `backend/qa/analytics_browser_server.py`, run Vite with VITE_BACKEND_PROXY_TARGET=http://127.0.0.1:18007 on port 5178, then run `qa/application_analytics_check.py` followed by `qa/application_analytics_auth_check.py`. The main journey expects a fresh QA server with no analytics events. Production build requires an explicit public HTTPS VITE_API_URL as enforced by the existing project build guard.

## Changed files

New backend: `backend/application_analytics/{__init__.py,models.py,serializers.py,ingestion.py,reporting.py,views.py,urls.py,taxonomy.py,taxonomy.json,tests.py}`, its `migrations/{__init__.py,0001_initial.py}` and `management/{__init__.py,commands/__init__.py,commands/cleanup_application_analytics.py}`.

New frontend: `frontend/src/analytics/{ActivityTracking.jsx,collector.js,collector.test.mjs,taxonomy.json}` and `frontend/src/pages/{ApplicationAnalytics.jsx,application-analytics.css}`.

Integration patches: `backend/config/{settings.py,urls.py}`, `backend/quotations/middleware.py`, `backend/.env.example`, `frontend/src/{App.jsx,api/client.js,context/AuthContext.jsx,layouts/DashboardLayout.jsx,config/navigation.js}`, `frontend/{package.json,package-lock.json}`.

QA/documentation: `backend/qa/analytics_browser_server.py`, `qa/{application_analytics_check.py,application_analytics_auth_check.py,application-analytics/}`, `tools/analytics_taxonomy.py`, `docs/plans/2026-10-27-analytics-phase1.md`, this report and the earlier audit/design document.

## Performance, issues and next steps

The collector is bounded and shared across authenticated screens; it does not introduce per-pixel, per-input or per-render API calls. Batch ingestion groups daily updates by module/day, uses atomic F increments and keeps deduplication inside the transaction. Reports use daily rows for volume/duration and bounded indexed raw-event queries for distinct sessions and drill-down. Date windows, lookup results, screen/milestone groups and timelines are bounded. PostgreSQL correctness was verified, but sustained production concurrency and large-volume load have not been benchmarked.

`npm audit` reports two pre-existing high-severity advisories affecting locked Vite 8.2.1 and follow-redirects 1.16.0. The same versions are present in HEAD's lockfile; neither is introduced by Recharts. No broad dependency upgrade was applied as part of analytics. The existing development email configuration warning also appears during backend tests.

Deployment remains: deploy the reviewed Phase 1 changes, configure the public frontend API URL, apply `python manage.py migrate application_analytics` to the intended environment, set retention and schedule `python manage.py cleanup_application_analytics` daily. Observe ingestion rejection/error rates, cache-backed throttle behavior across workers and query latency on actual production volume. No production database or deployment was changed during implementation.

Phase 2 remains deferred: verified business milestones, adoption/eligibility denominators, configurable funnels, inferred improvement insights and exports. A production smoke check after deployment and a volume/concurrency exercise are the next operational steps for Phase 1.
