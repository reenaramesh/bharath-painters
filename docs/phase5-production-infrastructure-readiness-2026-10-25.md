# Phase 5 — Production infrastructure readiness

Date: 25 October 2026. Baseline: Phase 4 report and exact changed-file manifest, both read before implementation. Branch remains `main`, HEAD `2d07f5a`; extensive pre-existing unrelated changes were preserved.

**PASS:** repository infrastructure safeguards and local auth regression evidence. **FAIL:** no unresolved failing application regression in the completed checks. **BLOCKED:** actual deployment/environment verification, shared live Redis and live email readiness. No purchase, real provider send, existing production database/account change, push or deployment occurred.

## Repository audit and repairs

- No Render blueprint/start/build configuration or connected deployment CLI was available in the repository baseline. There is no local Vercel project link or Render/Vercel connector. Deployed environment values, service plans, ingress behavior, database/cache URLs and worker availability were **not verified**.
- Existing Vercel SPA rewriting and frontend/backend environment examples were reviewed. Prepared `backend/build.sh` and `start.sh`, aligned platform-URL examples and added a precise environment/deployment runbook. Build deliberately does not migrate; startup checks configuration, unapplied migrations and shared Redis. Access log format omits paths/query/headers/bodies to avoid logging activation URLs.
- Production now defaults to **`AUTH_EMAIL_ENABLED=false`**. Both that switch and Brevo's separate explicit live-send switch are required before sending. An active exact-match sender is still checked by the existing Brevo adapter before POST. Disabled mode is explicitly reported by `accounts.W004`; it allows infrastructure preparation without mail credentials. File/console/locmem/dummy production transports remain errors and are never fallback transports.
- Production auth requires a single shared Redis primary. Process-local/file/dummy/database-cache configurations fail deployment checks and auth fails closed if shared storage is missing/unavailable. Added `redis==6.4.0`, bounded client timeouts and verified TLS options. Production IP limits use atomic Redis ADD/INCR instead of a racy list read/modify/write. Windows are fixed UTC windows; boundary bursts across adjacent windows remain possible and are documented.
- Production checks enforce PostgreSQL, public allowed backend/frontend origins, HTTPS redirect, secure cookies, restricted proxy trust, trusted origins and durable queued recovery. Wildcard hosts, all-address proxy trust and unsafe TLS options are rejected. HSTS preload/subdomain claims now require explicit opt-in; they stay off in this phase.
- Removed account-dependent hashing/provider I/O from the public production forgot-password request. Every valid submitted identity inserts the same private queue shape and receives the same generic response. A worker later resolves eligibility and calls the **existing** OTP issuer. Existing routes, response keys, synchronous development behavior and old signed recovery envelopes remain supported. No timing-equality claim is made for all possible infrastructure noise; the identified known-account provider branch is removed from the request.
- Added only `accounts.0039_password_recovery_request`: a private durable queue linked to existing OTP records. No historical account/role/password/OTP data rewrite. Worker job locking prevents duplicate concurrent processing. Delayed resend limits defer work; hourly-limit handling can reuse a still-valid, unverified, unused current code without sending again, retaining one-time verification.
- Added production Vite guards requiring a safe explicit API URL and rejecting server credentials in `VITE_` variables without exposing their values. Vercel configuration adds no-referrer/nosniff and no-store headers on token/recovery screens. The existing React forms and business UI were not changed.

Independent read-only security review identified two queue edge cases, first delayed resends and then hourly caps. Both were reproduced in failing tests and repaired. A final seven-case regression reproduced missing hash work on unknown, expired, used, attempt-limited, already-verified, disabled-account and changed-email reset-code checks. Those rejection paths now perform one configured dummy hash; normal checks still hash once and attempt/token rules remain unchanged. This reduces the dominant hash-work timing signal; database-query and lock-contention differences are not equalized. Existing reset expiry, target-email/current-password binding, active-account checks and token consumption remain authoritative.

## Verification

| Check | Result / evidence |
|---|---|
| SQLite auth regressions | **PASS: 196 run, 192 passed, four PostgreSQL-only tests skipped** — `output/phase5-backend-timing-final.txt` |
| PostgreSQL final run | **PASS: 196/196, zero skips, successful cleanup** — `output/phase5-postgres-timing-final.txt` |
| PostgreSQL full-rehearsal run | **PASS: 195/195, zero skips, successful cleanup** — `output/phase5-postgres-verified.txt` |
| Prior PostgreSQL run | **PASS: 194/194, no skips; cleanup exit 0** — `output/phase5-postgres-final.txt` |
| Fresh PostgreSQL migration rehearsal | **PASS: 249 migrations**, including revised additive queue migration — `backend/.qa-temp/phase5-pg-f7460bo3/migrations.txt` |
| Frontend auth/session/build-guard tests | **PASS: 36/36** — `output/phase5-frontend-final.txt` |
| Django local system check | **PASS**, expected file-email warning — `output/phase5-local-check.txt` |
| Migration drift | **PASS: No changes detected** — `output/phase5-migrations-final.txt` |
| Production check with synthetic PostgreSQL/Redis configuration and email disabled | **PASS**, no network proof — `output/phase5-production-disabled-check.txt` |
| Offline deployment guards | **PASS: 14 allow/reject cases** — `output/phase5-deployment-guards.jsonl` |
| Full frontend lint | **PASS**, 43 existing warnings — `output/phase5-lint.txt` |
| Changed infrastructure frontend lint | **PASS**, no output/errors — `output/phase5-targeted-lint.txt` |
| Production build | **PASS: 2,290 modules** — `output/phase5-build-final.txt` |
| Frontend secret guards | **PASS:** fake backend key absent from bundle; forbidden VITE key blocks build without printing its fake value — build output and `output/phase5-forbidden-frontend-secret.txt` |
| Deployment script syntax / Vercel JSON | **PASS** local Bash syntax and JSON parsing; actual hosted script/headers not exercised |
| Real queued API → frontend journey | **PASS: Customer and Contractor** — `output/phase5-browser-queued.txt`, `output/phase5-browser-queued-contractor.txt` |

Three expected synthetic production warnings remain: email deliberately disabled (`accounts.W004`), HSTS subdomains not asserted (`security.W005`) and preload not enabled (`security.W021`). These do not establish hosted readiness. Startup still rejects deployment errors and cannot proceed without reachable shared Redis.

PostgreSQL was provisioned as a **new loopback-only 18.4 cluster**, separate from the existing installed Windows service and its credentials/data directory. The full final rehearsal used `backend/.qa-temp/phase5-pg-f7460bo3`, port **52183**, with fake fixtures only; that cluster was stopped. Test files are retained. Initial test-harness issues with Windows inherited pipes and threaded persistent connections were corrected; a printed test OK followed by cleanup failure was not counted as a successful run. The existing `postgresql-x64-18` service was left running and untouched. A final runner hardening also forces synthetic signing/provider settings so future production-configured shells cannot sign fixture tokens with a live key; rerun evidence is in `phase5-backend-isolated-final.txt` and `phase5-postgres-isolated-final.txt`.

Concurrency coverage includes simultaneous code verification, simultaneous reset consumption, two workers claiming one queued request and employee setup/link lock ordering. All four roles retain their seeded permissions and records. No real existing-account login or production-data upgrade rehearsal was performed.

Browser checks used a disposable Django database, a fixture-only queue worker and the Django file email backend. Authentication responses were real, not mocked. Fake-recipient emails are retained in `backend/.email-output/phase5-audit-2026-10-25/`; normal local files remain in `backend/.email-output/`. Automated tests use locmem email. No new manual browser/device/screen-reader walkthrough or live Brevo/SMTP/OAuth test is claimed; Phase 4 responsive evidence remains the UI baseline.

## BLOCKED items and next actions

1. **Hosted access/configuration:** an authorized operator must compare real Render/Vercel values against the runbook, verify current service identities/regions/plans, ingress header sanitization, secure cookies, served headers and URL ownership. Repository examples are not deployed facts.
2. **Real shared Redis:** no disposable Redis/Docker server or WSL distribution was available. Atomic counter/failure/TLS contracts were tested offline; actual network/TLS/ACL/noeviction and cross-instance behavior remain unverified. Configure an authorized staging Redis primary, then run the prepared independent-client health probe and two-instance throttling smoke tests. No local fallback is approved.
3. **Existing-data rehearsal/backup:** fresh-cluster PostgreSQL tests do not replace restoring a protected production backup to staging and reviewing all pending migrations. The working tree includes unrelated changes; do not release them implicitly.
4. **Worker and live delivery:** keep `AUTH_EMAIL_ENABLED=false`, `BREVO_LIVE_ENABLED=false` and no new real provider credentials in this phase. A future authorized private worker, verified sender and controlled real inbox test are needed before enabling recovery/registration mail. Sandbox never proves delivery.
5. **Operational/privacy checks:** monitor queue age/failures and define an approved retention policy. Confirm token-safe access logs, private mail/storage directories, cache isolation and staging/manual role/mobile checks. A crash between provider acceptance and transaction commit can result in another send; no exactly-once delivery guarantee is claimed.

See [the exact environment checklist and backup/migration/rollback/smoke-test runbook](phase5-production-environment-and-deployment-2026-10-25.md) and [the changed-file manifest](phase5-changed-files-2026-10-25.txt). Nothing in this report authorizes deployment or live email enablement.

## Reproduce safely

From `backend`, `venv\Scripts\python.exe qa\auth_email_tests.py` uses in-memory SQLite/locmem mail. `venv\Scripts\python.exe qa\auth_postgres_tests.py` provisions and stops its own retained local PostgreSQL cluster; the runner refuses an unverified test database URL. `qa\auth_deployment_checks.py` runs only synthetic configuration checks, not provider/cache connectivity.

From `frontend`, run `node --test src/api/client.recovery.test.mjs src/api/refreshedSession.test.mjs src/components/RegistrationConsent.test.mjs src/pages/auth-flows.test.mjs src/utils/productionEnvironment.test.mjs`, `npm.cmd run lint`, and `npm.cmd run build` with a safe explicit `VITE_API_URL`. Do not populate any frontend mail/database secret. The final 196-test PostgreSQL run used `--skip-migration-rehearsal` (current-model regressions); the separate 249-migration rehearsal evidence above remains authoritative for schema application. Its final disposable cluster `backend/.qa-temp/phase5-pg-vjd8cmbx`, port 61729, was stopped successfully.
