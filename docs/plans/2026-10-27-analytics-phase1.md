# Application Analytics Phase 1

Approved scope: the user's Phase 1 implementation request and the audited design in `docs/specs/2026-10-27-application-analytics-design.md`.

Architecture: dedicated Django application with account-bound UUID sessions, immutable deduplicated events and transactional per-user daily module aggregates. React collector runs only inside the authenticated shell. Reports independently enforce ADMIN role.

- [x] Audit routes, auth, memberships, existing audit logging and reusable UI.
- [x] Write API tests and confirm missing-endpoint failures.
- [x] Implement models, strict batch ingestion, taxonomy and migrations.
- [x] Implement bounded period/role/module/user reporting and retention.
- [x] Test and implement foreground collector, route and scroll tracking.
- [x] Add accessible admin route, real overview charts, module ranking and Bharath ID lookup.
- [x] Run backend/frontend checks and real browser journey at required widths.
- [x] Publish changed-file, metric, privacy and verification report.

Verification commands: `backend/venv/Scripts/python.exe backend/qa/auth_email_tests.py application_analytics.tests`; `node --test frontend/src/analytics/collector.test.mjs`; frontend build and lint; isolated Python Playwright browser check. No existing business data or deployment configuration is mutated by QA.

Design brief: existing Bharath dashboard typography and tokens, neutral surfaces and brand accent, dense analytical hierarchy inspired by GA. The primary comparison is ranked module usage, with equivalent semantic tables for charts. Native labeled filter controls; explicit loading, empty, failure and populated states; 44px touch targets; no decorative animation.
