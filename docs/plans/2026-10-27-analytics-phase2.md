# Application Analytics Phase 2 Implementation Plan

> For agentic workers: use subagent-driven-development for isolated tasks and independent reviews. Preserve the current working tree; no broad cleanup or automatic commits.

**Goal:** deliver verified advanced activity reporting from real supported application workflows.

**Architecture:** extend the existing account-bound collector, strict Django ingestion and admin reports. Share a static action taxonomy; keep optional event context additive. Aggregate exact metrics in SQL and bound journey traversal with explicit coverage.

**Tech stack:** existing Django/DRF, PostgreSQL, React Router, Axios, Recharts and native Python Playwright.

- [x] Verify Phase 1 in actual code, disposable PostgreSQL migrations, backend/frontend tests and browser activity.
- [x] Audit actual routes, handlers, roles and supported four verification journeys.
- [x] Add failing backend tests for new event context, filters, pagination, workflow metrics, audit, retention and CSV.
- [x] Implement additive event migration, strict action allowlist, authenticated ingestion and efficient admin-only behaviour reports.
- [x] Add failing collector tests; implement visit/sequence context, lifecycle, navigation, foreground-only engagement, workflows and sanitized actions/errors.
- [x] Map real API success handlers and explicit UI actions; verify no arbitrary content enters events.
- [x] Extend existing Admin Analytics UI with user/session timelines, journey exploration, module drill-down and CSV; cover loading/empty/error states.
- [x] Add disposable business fixtures and real browser checks for all four supported journeys and admin privacy.
- [x] Run full focused backend/frontend suites, PostgreSQL migration rehearsal, lint, build and responsive visual checks.
- [x] Complete independent spec, quality and security reviews; fix findings; publish actual evidence and remaining limits.

Relevant paths: backend/application_analytics/{models,serializers,ingestion,reporting,views,urls}.py; new behavior.py and actions.json; frontend/src/analytics/{collector,ActivityTracking,apiActivity,features} and pages/ApplicationAnalytics.jsx plus analytics UI components. QA remains isolated under backend/qa and qa/application-analytics-phase2. Tests use existing backend/qa/auth_email_tests.py and auth_postgres_tests.py, node --test, npm.cmd run build and native Python Playwright.
