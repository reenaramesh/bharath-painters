# Phase 4 — Authentication stabilization and deployment readiness

Date: 25 October 2026. Branch: `main`, HEAD `2d07f5a`.

**Local authentication: PASS. Live deployment readiness: FAIL / blocked pending configuration and delivery verification.** No push or deployment was performed. Existing users, passwords, roles and business data were not migrated, modified or deleted. All write tests used disposable databases and fake recipients.

## Review and fixes

The previous audit evidence was inspected and the checks were rerun. Fresh baseline results were 158 backend tests (157 passed, one skipped) and 33 frontend tests passed. Previous reports were not treated as proof of current success.

1. Added `BREVO_LIVE_ENABLED`, default **false**. A non-sandbox Brevo send requires explicit opt-in, then an authenticated `GET /v3/senders` must return an active sender matching `DEFAULT_FROM_EMAIL`. Inactive, missing, mismatched, malformed, redirected and failed lookup responses prevent the send POST. All provider tests use mocks; no Brevo account was contacted.
2. Production password recovery now returns a uniform **503** when global email configuration is unavailable, before account lookup or challenge creation. Known and unknown accounts receive the same response. Registration already failed closed for unavailable production email.
3. Production email links require a public HTTPS `FRONTEND_URL` origin. Paths, credentials, query strings, fragments, local/private addresses, trailing-dot local aliases and browser-style numeric/hex loopback aliases are rejected. Saved admin OTP policy URLs cannot override the server origin in authentication emails. Saved admin records and non-authentication profile URLs remain intact.
4. Made `CORS_ALLOWED_ORIGINS` environment-configurable. Localhost origins are development defaults only. Deployment checks require the frontend origin in both CORS and CSRF settings. Render startup refuses `DJANGO_DEBUG=true`, including the previous implicit debug default.
5. Added regressions for the above, registration-code binding to user/current email/expiry, actual CORS middleware preflight, and frontend handling of production email unavailability without falsely announcing a sent code.

New behavior defects were reproduced by failing tests before the fixes. Independent read-only security review identified the saved-admin-URL override and numeric host aliases; both were repaired. No additional token-binding or replay bypass was found.

## Verification evidence

| Check | Result | Evidence |
|---|---|---|
| Backend authentication/workflow/permission tests | **PASS: 171 run, 170 passed, one skipped, zero failures** | `output/phase4-backend-final.txt` |
| Frontend auth/consent/session tests | **PASS: 34 passed, zero failures** | `output/phase4-frontend.txt` |
| Django local system check | **PASS**, expected local-mail warning `accounts.W001` | `output/phase4-check-local-final.txt` |
| Migration drift | **PASS: No changes detected** | `output/phase4-migration-check.txt` |
| Migration graph/plan | **PASS** | `output/phase4-migration-plan.txt` |
| Full migration rehearsal | **PASS: 248 migrations applied to fresh in-memory SQLite** | `output/phase4-migration-rehearsal.txt` |
| Production system check, synthetic Brevo settings | **PASS**, shared-cache warning `accounts.W002`; no provider call | `output/phase4-check-production.txt` |
| Offline deployment guard matrix | **PASS: eight expected allow/block cases** | `output/phase4-deployment-guards-final.jsonl` |
| Full frontend lint | **PASS**, 43 existing warnings, zero errors | `output/phase4-lint.txt` |
| Targeted authentication lint | **PASS**, no warnings/errors | `output/phase4-auth-lint.txt` |
| React production build | **PASS**, 2,290 modules | `output/phase4-build.txt` |
| Actual React → Django journeys | **PASS: Customer, Contractor, Painter, in-house Employee** | `output/phase4-final-browser-{customer,contractor,painter,employee}.txt` |
| Responsive/auth UI browser checks | **PASS: 10 states × 360, 390, 768, 1440px** | `output/phase4-browser-ui.txt`; `docs/previews/auth-ui-2026-10-25/ui-audit.json` and 40 PNGs |

The skipped backend test requires database `SELECT FOR UPDATE` support. SQLite cannot establish PostgreSQL concurrency correctness. Migration rehearsal establishes a fresh-schema path, not an upgrade rehearsal against a copy of existing production data.

Backend negative cases include invalid/expired/reused codes and reset tokens, wrong user/email/purpose, changed passwords/emails, disabled accounts, password validation, cooldowns, IP throttling, spoofed forwarding headers, malformed requests, and employee setup ownership/authorization. Seeded existing-role fixtures retain role-specific access and linked records after password recovery. Real existing-account logins were not performed.

Browser integration uses real local API responses forwarded to a disposable loopback Django server and reads generated file emails. It does not mock authentication responses. A separate UI check deliberately mocks responses to exercise loading, retries, expiry/error screens and responsive states. The UI check includes keyboard/focus checks and axe against authentication **main** content. Representative desktop/mobile screenshots were visually inspected. The existing Language/Script selector outside a landmark remains outside this auth scope.

**No manual browser/device/screen-reader session, real Google sign-in, provider send, inbox/spam delivery test or production hosting dashboard audit is claimed.**

## Authentication behavior retained

- Existing mobile/password login remains available before email verification. Verified recovery-email login and recovery require email ownership verification. Business identity verification remains separate.
- Existing OTP model/routes are reused. Default policy is a hashed six-digit code, 10-minute expiry, five attempts, 60-second resend cooldown and five issues/hour/purpose; active saved OTP policy can configure these limits.
- Verification is bound to the account, purpose and current target email. Reset sessions also bind the current password state. Successful reset consumes outstanding challenges and makes its reset token immediately unusable.
- Signed reset/request envelopes have a one-hour signing limit, with the underlying OTP expiry also enforced. Employee setup links use the existing seven-day token and become unusable after password setup.
- Existing JWT sessions retain their configured lifetime after password reset. No forced global session invalidation was added.

## Email files and frontend routes

Normal local development directory:

`D:\projects\Bharath Painters Application\backend\.email-output\`

The browser run generated fake-recipient email files under `backend/.qa-temp/auth-browser-w1e79zrk/emails/`. Retained copies are in `backend/.email-output/phase4-audit-2026-10-25/`. These private ignored directories contain authentication codes and must never be served or committed. File generation proves local flow only.

| Route | Purpose |
|---|---|
| `/register` | Contractor / Painter registration |
| `/customer-register` | Customer registration; optional email |
| `/verify-email` | Resume email verification / resend with credentials |
| `/forgot-password` | Request/resend code, verify code, set new password |
| `/login` | Mobile / verified-email login |
| `/account-security` | Authenticated recovery email / password settings |
| `/employee-activation/:token` | Existing in-house employee first-password setup |

## Required environment configuration

Do not paste production secrets into frontend files or commit them. Hosting dashboard values were not accessible or changed in this audit.

| Backend / Render setting | Requirement |
|---|---|
| `DJANGO_DEBUG` | `false`; Render debug startup is blocked |
| `DJANGO_SECRET_KEY` | Strong stable production secret; preserve across deployments |
| `DATABASE_URL` | Existing persistent production PostgreSQL database; back up before migration |
| `DJANGO_ALLOWED_HOSTS` | Actual API hostnames, without schemes; `RENDER_EXTERNAL_HOSTNAME` is appended automatically |
| `FRONTEND_URL` | Exact public HTTPS frontend origin, no path; e.g. `https://bharath-painters-chi.vercel.app` |
| `CORS_ALLOWED_ORIGINS` | Comma-separated exact frontend origins, including `FRONTEND_URL` |
| `CSRF_TRUSTED_ORIGINS` | Include that same HTTPS frontend origin |
| `EMAIL_PROVIDER` | Explicit `BREVO` recommended for this adapter; existing `SMTP`, `DJANGO`, `AUTO` remain supported |
| `DEFAULT_FROM_EMAIL` | Actual provider-verified sender, optionally with display name |
| `BREVO_API_KEY` | Backend-only real Brevo key; never `VITE_` prefixed |
| `BREVO_SANDBOX` | `false` for live delivery; sandbox drops mail and never proves delivery |
| `BREVO_LIVE_ENABLED` | Leave `false` until sender verification and deliberate live enablement; runtime sender preflight remains mandatory |
| `EMAIL_TIMEOUT` | Bounded provider timeout; default 15 seconds per request |
| `DJANGO_CACHE_BACKEND`, `DJANGO_CACHE_LOCATION` | A supported cache shared by every production worker/instance; locmem is not deployment-ready |
| `AUTH_TRUSTED_PROXY_CIDRS` | Only verified actual proxy CIDRs; do not trust every public IP |
| `SECURE_SSL_REDIRECT`, `SESSION_COOKIE_SECURE`, `CSRF_COOKIE_SECURE` | `true` behind correctly configured HTTPS proxy |
| `SECURE_HSTS_SECONDS` | Production default 31536000; verify HTTPS/domain policy before enabling preload/subdomains |
| `EMAIL_SETUP_ENCRYPTION_KEY` | Stable backend Fernet key if retaining AUTO encrypted legacy providers |
| SMTP alternative | Existing `EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`, mutually exclusive TLS/SSL settings; authenticated live SMTP required |

Vercel: project root `frontend`, build `npm run build`, output `dist`; configure **Production** `VITE_API_URL=https://<actual-api-host>/api`. Rebuild after changing it. `VITE_GOOGLE_CLIENT_ID` is needed only if Google sign-in is enabled and must match backend `GOOGLE_OAUTH_CLIENT_ID`. Never expose mail credentials using `VITE_` variables. Existing `frontend/vercel.json` rewrites app routes to `index.html` for direct verification/reset URL loading.

Local development: `DJANGO_DEBUG=true`, `EMAIL_PROVIDER=DJANGO`, `EMAIL_BACKEND=django.core.mail.backends.filebased.EmailBackend`, `FRONTEND_URL=http://localhost:5173`. Automated backend tests explicitly select `django.core.mail.backends.locmem.EmailBackend` and an ephemeral database.

## Remaining blockers and safe release checklist

- [ ] Confirm actual Render/Vercel environment values, API/frontend URLs, DNS and proxy trust. Synthetic settings checks do not verify hosted secrets or connectivity.
- [ ] Verify the sender/domain in Brevo, authenticate the sending domain as required by the provider, set backend-only credentials, disable sandbox and deliberately enable live sending. Runtime active-sender checks alone do not prove inbox delivery.
- [ ] Configure and validate a shared throttle cache. The synthetic production check currently warns about process-local cache.
- [ ] Run skipped concurrency/lock-order tests against PostgreSQL and rehearse migrations against a backed-up staging copy. No business database was changed here.
- [ ] Run `manage.py check --deploy` using actual deployment settings and make the deployment pipeline fail if it exits nonzero. Run migration drift and auth tests before release.
- [ ] Check deployed CORS preflights, HTTPS redirect/proxy handling, direct SPA routes and cookie/security headers from the real frontend origin.
- [ ] After separate authorization, test one controlled real-recipient verification/resend/reset journey and inspect provider acceptance plus actual inbox/spam delivery. Never use sandbox acceptance as proof.
- [ ] Complete manual mobile/keyboard/screen-reader review and a staging role-permission smoke test.
- [ ] Review the full existing dirty working tree before any commit/release; this auth audit does not approve unrelated pending changes.

Known residual security limitation: account response bodies are generic, but known-account synchronous hashing/provider I/O can differ in timing from unknown accounts. Eliminating this timing channel requires a durable asynchronous delivery design and equivalent public request processing; it was not introduced as a second authentication system in this phase. Existing active JWT lifetime is also unchanged.

## Reproduction

From `backend`:

```powershell
.\venv\Scripts\python.exe qa\auth_email_tests.py
.\venv\Scripts\python.exe qa\auth_deployment_checks.py
# Run the following with the intended local/staging/production environment:
.\venv\Scripts\python.exe manage.py check
.\venv\Scripts\python.exe manage.py check --deploy
.\venv\Scripts\python.exe manage.py makemigrations --check --dry-run
.\venv\Scripts\python.exe manage.py migrate --plan
```

From `frontend`:

```powershell
node --test src/pages/auth-flows.test.mjs src/components/RegistrationConsent.test.mjs src/api/client.recovery.test.mjs src/api/refreshedSession.test.mjs
npm.cmd run lint
npm.cmd run build
```

Actual changed source/config/test files are listed in `phase4-authentication-files-2026-10-25.txt`. There are no new migrations in this phase.

Provider contract references: [Brevo sender status](https://developers.brevo.com/reference/get-senders), [Brevo sandbox](https://developers.brevo.com/docs/using-sandbox-mode), [Render environment variables](https://render.com/docs/environment-variables), [Vercel framework environment variables](https://vercel.com/docs/environment-variables/framework-environment-variables).
