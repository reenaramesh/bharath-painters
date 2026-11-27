# Phase 5 production environment and safe deployment runbook

This is a prepared configuration/runbook, **not a deployment**. No hosting dashboards or deployed environment values were accessible. Do not paste this template over existing secrets. Preserve the current Django secret, encryption keys, database and storage configuration.

The repository references `bharath-painters-api.onrender.com` and `bharath-painters-chi.vercel.app`. These are configuration examples, not verified service ownership or deployed settings. Existing platform subdomains avoid a domain purchase. Replace them with the actual existing service addresses if different.

## Render web service checklist

| Setting | Prepared value / placeholder | Required action |
|---|---|---|
| Root directory | `backend` | Confirm in the existing service |
| Build command | `bash build.sh` | Installs requirements and collects static files; deliberately does not migrate |
| Start command | `bash start.sh` | Runs deployment checks, checks unapplied migrations, probes shared Redis, then starts Gunicorn on `$PORT` |
| Auto-deploy | Keep disabled during this review | No push/deployment is authorized by this phase |
| `DJANGO_DEBUG` | `false` | Required; debug startup on Render is refused |
| `DJANGO_SECRET_KEY` | `<EXISTING_STABLE_SECRET>` | Keep server-only; do not rotate as a setup step |
| `DATABASE_URL` | `<EXISTING_PRIVATE_POSTGRES_URL>` | Persistent PostgreSQL; use provider-supported TLS, e.g. `sslmode=require`; never point to a test DB |
| `DJANGO_ALLOWED_HOSTS` | `bharath-painters-api.onrender.com` | Exact API hostname(s), no scheme/path/wildcard; Render's external hostname is also appended |
| `BHARATH_PUBLIC_BACKEND_URL` | `https://bharath-painters-api.onrender.com` | Origin only; host must be allowed |
| `FRONTEND_URL` | `https://bharath-painters-chi.vercel.app` | Origin only, no `/api`, path, query or credentials |
| `CORS_ALLOWED_ORIGINS` | `https://bharath-painters-chi.vercel.app` | Explicit comma-separated allowed frontend origins; no wildcard/HTTP local origins |
| `CSRF_TRUSTED_ORIGINS` | `https://bharath-painters-chi.vercel.app` | Include the same frontend origin; review all effective trusted origins |
| `DJANGO_CACHE_BACKEND` | `django.core.cache.backends.redis.RedisCache` | Required for production auth; locmem/file/dummy/DB cache are not approved substitutes in this implementation |
| `DJANGO_CACHE_LOCATION` | `<ONE_PRIVATE_REDIS_PRIMARY_URL>` | Exact provider URL, isolated per environment, shared by every API instance; no replica list or query overrides |
| Redis TLS | `rediss://<USER>:<PASSWORD>@<HOST>:<PORT>/0` when using TLS | Certificate and hostname verification stay on; private Render `redis://` URLs may be used only on the verified private network |
| `DJANGO_CACHE_TIMEOUT` | `300` | Individual auth counters/cooldowns set their own bounded expiries |
| `AUTH_TRUSTED_PROXY_CIDRS` | Empty until actual proxy ranges are verified | Empty conservatively groups by direct peer; never use `0.0.0.0/0` or `::/0`. Verify actual header chain before accepting per-client limits |
| `SECURE_SSL_REDIRECT` | `true` | Confirm real HTTPS ingress and absence of redirect loops |
| `SESSION_COOKIE_SECURE` | `true` | Required |
| `CSRF_COOKIE_SECURE` | `true` | Required |
| `SECURE_HSTS_SECONDS` | `31536000` | Current production default; confirm the HTTPS policy before release |
| `SECURE_HSTS_INCLUDE_SUBDOMAINS` | `false` | Do not assert control of other subdomains without review |
| `SECURE_HSTS_PRELOAD` | `false` | Do not submit/preload a domain in this phase |
| `DJANGO_MEDIA_ROOT` | `<EXISTING_PERSISTENT_MEDIA_LOCATION>` | Preserve existing documents/photos/private catalogue storage; do not replace with empty ephemeral storage |
| `JWT_ACCESS_MINUTES`, `JWT_REFRESH_DAYS` | Preserve current approved values | Defaults 30 minutes / seven days; active-session policy is unchanged |
| `GOOGLE_OAUTH_CLIENT_ID` | `<EXISTING_GOOGLE_WEB_CLIENT_ID>` if enabled | Match frontend client ID and real authorized origins; no real OAuth test was performed |
| `EMAIL_SETUP_ENCRYPTION_KEY` | `<EXISTING_STABLE_FERNET_KEY>` if used | Preserve encrypted legacy settings; never expose to Vercel |

`SECURE_PROXY_SSL_HEADER` remains `('HTTP_X_FORWARDED_PROTO', 'https')`; `USE_X_FORWARDED_HOST` remains Django's default false. The platform must strip/spoof-proof incoming forwarding headers. Repository settings checks cannot prove ingress behavior. JWT APIs use Authorization headers; secure cookie/CSRF configuration also protects Django's session/admin surfaces.

Prefer a dedicated, protected Redis primary with `noeviction` for security counters. Use the same cache URL/namespace across API instances and releases. Stage and production must not share security budgets. The client has bounded two-second connect/read timeouts. Errors fail auth closed with a generic 503; there is no local-cache fallback. Counter windows are fixed UTC windows, with atomic ADD/INCR; requests at a window boundary can use the budgets of both adjacent windows.

## Settings that must remain disabled now

| Variable | Phase 5 value | Later enabling requirements |
|---|---|---|
| `AUTH_EMAIL_ENABLED` | **`false`** | Explicit separate authorization, validated sender, private worker, shared cache and controlled real-delivery verification |
| `BREVO_LIVE_ENABLED` | **`false`** | Explicit opt-in; runtime active-sender preflight also remains required |
| `BREVO_API_KEY` | **Empty** unless already privately stored | Backend secret only; never print or copy into frontend variables |
| `BREVO_SANDBOX` | `false` | Sandbox may be mocked in tests; sandbox acceptance never proves delivery |
| `EMAIL_PROVIDER` | `BREVO` | Explicit provider avoids legacy AUTO fallback ambiguity |
| `EMAIL_BACKEND` | `django.core.mail.backends.smtp.EmailBackend` | Unused for explicit Brevo; never configure file/console/locmem/dummy as a production transport |
| `PASSWORD_RECOVERY_DELIVERY_MODE` | **`queued`** | Production synchronous recovery is rejected |
| `DEFAULT_FROM_EMAIL` | `<YOUR_LATER_VERIFIED_SENDER_ADDRESS>` | Must match an active Brevo sender before any real send; no domain purchase is required by this code |
| `EMAIL_TIMEOUT` | `15` | Applies separately to sender lookup and send requests |

With email disabled, email-dependent public registration/recovery returns unavailable; existing login, valid already-issued verification/reset sessions and employee setup remain governed by their existing permissions. The disabled-mode system warning is deliberate. A production local mail backend remains a deployment error.

Do not start or provision a paid worker in this phase. When later authorized and ready, use a private worker with the **same release, database, frontend URL and backend-only email settings**, running `python manage.py process_auth_emails`. Apply migrations first. Before starting, use the same deployment/migration/cache checks as the web service. `--once` processes at most one due job. A missing/misconfigured provider or disabled email stops the command without sending.

Monitor pending job age, failures, worker health and delivery diagnostic codes. Requests older than the OTP policy's expiry are skipped. Short issuer cooldowns are deferred; hourly limits may reuse only an existing valid unused code, without sending another email or weakening replay checks. No raw OTP or password is stored in the queue. Establish an approved retention policy for submitted numbers; this phase does not delete historical data.

A worker crash after provider acceptance but before database commit can cause a subsequent attempt to send again; this is not an exactly-once delivery guarantee. Concurrent workers lock/skip the same job, and only the current OTP remains usable. Provider failures are recorded safely; a user can request again subject to the same limits.

## Vercel checklist

| Setting | Prepared value | Notes |
|---|---|---|
| Project root | `frontend` | Confirm the existing project, not a new duplicate |
| Include source outside root | Enabled | `vite.config.js` imports `../tools/transliteration/vite-plugin.mjs` |
| Install | `npm ci` | Preserve the checked-in lockfile |
| Build | `npm run build` | Production build requires an explicit safe API URL |
| Output | `dist` | Existing Vite build output |
| Production `VITE_API_URL` | `https://bharath-painters-api.onrender.com/api` | Must match the actual backend; build again after an environment change |
| `VITE_GOOGLE_CLIENT_ID` | Existing public client ID, if used | Match backend Google ID; no client secret |
| Preview environment | Separate staging API/origins | Never point untrusted previews at the production DB/API or add wildcard preview origins |
| `vercel.json` | SPA rewrite plus token-page privacy headers | Prepared locally; direct-link loading and actual served headers remain a deployed smoke-test gate |

Never place Brevo, SMTP, Django, database or Redis credentials in **any** `VITE_` variable. A build guard rejects these names without printing their values. Backend environment values are not automatically Vercel settings. The bundle canary check used a fake backend-only key, not a real credential.

## Safe rollout order — not executed

1. Review and isolate the auth release from the large pre-existing dirty working tree. Review every pending migration in the intended release, including dependencies; this phase approves no unrelated business changes. Record a deployable rollback artifact and existing environment settings privately.
2. Confirm existing Render/Vercel services, database, storage and Redis ownership/plan/region. Do not provision paid resources without authorization. Keep auto-deploy and both live-email flags off.
3. Take a production PostgreSQL backup using credentials from a protected service/password file, not shell arguments. For example, `PGSERVICE=production_backup pg_dump --format=custom --no-owner --no-acl --file=/secure/backups/pre-phase5.dump`. Store it privately outside ephemeral app storage. Verify it with `pg_restore --list` and restore to a **separate disposable staging database**, e.g. `pg_restore --dbname='service=phase5_restore' --no-owner --no-acl /secure/backups/pre-phase5.dump`. Never restore over the active database as a rehearsal.
4. Rehearse migration order/permissions on that staging copy. Run `makemigrations --check --dry-run`, `migrate --plan`, auth tests and `check --deploy`. The new auth migration is **`accounts.0039_password_recovery_request`**, additive only. Existing accounts/OTP records are not rewritten. Local fresh-cluster tests are not a production-data upgrade rehearsal.
5. Build the reviewed backend artifact. Run the reviewed migration plan once, under an authorized migration operator, before starting new code/worker. Keep old code compatible with the additive table. **Do not run migrations automatically from a build or every web worker.** If Render pre-deploy support is unavailable on the current plan, use an authorized one-off operational step instead.
6. Configure one shared Redis primary and test it from the actual service network. `python manage.py check_auth_infrastructure` checks independent clients using only a random 30-second health key; it never clears account or cache data. Its execution against live infrastructure remains unauthorized in this phase. Verify actual cross-instance limits, TLS and proxy source identity in staging.
7. Deploy the web artifact with email disabled. `start.sh` refuses failed deployment checks, unapplied migrations or an unavailable cache. Avoid mixed old/new auth throttle policies during rollout; use a controlled single-version auth cutover. Do not let a new worker consume requests before its table/code are ready.
8. Build/deploy the frontend only after its API URL and backend allowlists match. Confirm direct SPA routes, CORS/CSRF, HTTPS and security headers. No domain/DNS purchase or change is required for the platform URLs.
9. Run the non-sending smoke tests below. Keep live email off. Provider sender validation and actual inbox tests require a separate authorized step; no sandbox result can substitute.

## Rollback

Disable `AUTH_EMAIL_ENABLED` and `BREVO_LIVE_ENABLED`, stop the private email worker and gate new recovery requests before rollback. Restore the previous reviewed application artifact/configuration while retaining the new queue table. Do not reverse/drop migration 0039 or rewind user passwords/data. Existing synchronous request envelopes continue to work on new code; queued envelopes may need recovery restarted on code predating queue support. Preserve the database, stable signing/encryption keys, media and shared cache namespace. Do not restore a backup over accounts modified since release without a separately authorized incident/reconciliation plan.

## Smoke tests after separate deployment authorization

- GET existing public registration/legal content; HTTP redirects to HTTPS and correct forwarded HTTPS avoids loops. Unexpected hosts/origins are rejected. Check real admin/session cookie Secure/HttpOnly/SameSite properties and CSRF enforcement.
- Test allowed and disallowed CORS preflights, including Authorization/Content-Type. Do not broadly allow preview URLs.
- While email is off, known and unknown recovery requests both return unavailable without provider calls; registration creates no accounts. Verify existing roles with approved staging fixtures, not new production accounts.
- Validate `/login`, `/verify-email`, `/forgot-password` and `/employee-activation/<synthetic-invalid-token>` direct loading and privacy headers. Use fake invalid tokens only; redact tokens and Authorization/body data from logs.
- Exercise per-scope limits through two API instances, unknown-number cooldowns and forged forwarding headers. Simulate Redis failure only in staging: auth must fail closed. No global cache flush.
- After later sender/worker authorization, test queued known/unknown requests, delayed resend, expiry and single-use reset using controlled **staging** recipients. Confirm provider acceptance and actual inbox delivery separately before considering live enablement.

References: [Render Django deployment](https://render.com/docs/deploy-django), [Render Key Value](https://render.com/docs/key-value), [Render workers](https://render.com/docs/background-workers), [PostgreSQL recovery/backups](https://render.com/docs/postgresql-backups), [Vercel monorepo source settings](https://vercel.com/docs/monorepos/monorepo-faq), [Django proxy/TLS settings](https://docs.djangoproject.com/en/5.2/ref/settings/#secure-proxy-ssl-header), [OWASP recovery guidance](https://cheatsheetseries.owasp.org/cheatsheets/Forgot_Password_Cheat_Sheet.html).
