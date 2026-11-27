# Bharath Painters authentication audit — 25 October 2026

## Scope and preservation

Audited current working-tree authentication before editing, then used failing
regressions to reproduce defects. Existing account/OTP models, API paths, IDs,
roles, business approvals and active login mechanisms are retained. No schema
migration, business-database write, push, commit or deployment was performed.
The employee account uses the existing PAINTER role plus IN_HOUSE membership.

Tests use representative existing/new accounts in disposable databases, not real
users' credentials. Unrelated application modules and earlier working-tree
changes were preserved. Jobs changes are limited to employee authentication and
the linking paths that could grant password-setup authority.

## Defects reproduced and fixed

1. A different contractor could claim an unregistered employee and obtain their
   password-setup link through either linking API. New links now require an
   already registered account. Setup issuance/use for pre-existing secondary
   memberships is also rejected; original-owner setup remains usable.
2. Stale contractor profile saves could restore pre-reset password/recovery state.
   The serializer reloads and locks the user and saves only explicitly changed
   fields. Legacy profile password changes require the current password and pass
   Django password validation.
3. OTPs issued before password changes through other save paths remained usable.
   Actual persisted password changes now atomically invalidate unused OTP records.
   Initial creation and ordinary field-specific updates preserve existing state.
4. Forged X-Forwarded-For could bypass IP limits. Auth throttles now use the actual
   peer unless explicitly configured proxy CIDRs are trusted, then walk the chain
   from the right. Employee activation is rate-limited too.
5. First-time Google linking trusted an unverified contact email, allowing account
   pre-hijacking. First linking now needs an already verified recovery address;
   existing immutable Google-subject bindings continue working.
6. JSON arrays/non-object authentication bodies caused 500 errors. Auth routes now
   return controlled validation errors, including employee setup routes.
7. Registration emails linked to Account Security instead of public verification.
   They now point to `/verify-email`; recovery points to `/forgot-password`.
8. Employee activation lacked loading/retry and retained stale forms/results when
   tokens changed. Login allowed overlapping/stale password or Google callbacks.
   These states now have guards, associated errors, input retention and cleanup.
   Registration plain-string error responses are rendered correctly.
9. Generic Brevo HTTP 2xx responses were falsely accepted. The single-email adapter
   now requires HTTP 201 and a nonempty messageId. SMTP errors have fixed safe
   authentication/TLS/connect/timeout/sender/recipient diagnostics.

## Expected login behaviour

Mobile/password login before email verification remains allowed, preserving the
existing application policy. Email-address login and password recovery require a
verified recovery email. Business identity/badge verification is separate.

The app uses email OTPs followed by a signed reset session, rather than reset
magic links. Expired, malformed and reused codes/sessions are rejected. Employee
password setup additionally uses a seven-day signed link, rejected after setup,
expiry, membership removal or disabled-account restrictions.

## Automated browser testing

Actual headless Chromium against the real disposable Django API and file email:

- Customer, Contractor and Painter: register, mobile login before verification,
  refusal of unverified email login, reload/resume, resend and email verification,
  forgot password, replacement code, invalid code, reset, token replay rejection,
  old-password rejection and verified-email/new-password dashboard login.
- In-house employee: employer creation, login refusal before setup, activation
  form mismatch, successful setup, used-link rejection, mobile login, email
  verification, recovery/reset and unchanged PAINTER role/permissions.

API interception in these tests forwards requests to the actual loopback backend;
it does not supply mocked auth responses. Mocked UI tests are separate: ten states
at 360, 390, 768 and 1440px, keyboard focus, error/retry/validation states and axe
within the auth main landmark. Evidence: `docs/previews/auth-ui-2026-10-25/`.

Manual browser/device testing, screen-reader testing, real existing-user sign-in,
real Google OAuth and real Brevo/SMTP sending were **not performed**.

## Final results

| Check | Result |
|---|---|
| Django auth/role/employee/permission regressions | 158 run: **157 passed, 1 skipped, 0 failed** |
| React auth/consent/HTTP/session tests | **33 passed, 0 failed** |
| Targeted auth lint and Git whitespace check | Passed |
| React production build | Passed, 2290 modules |
| Actual automated API/browser role journeys | Four passed |
| Mocked responsive UI/keyboard/axe main checks | Passed at four widths |
| Django local system check | Exit 0, expected accounts.W001 local-email warning |
| Synthetic production Brevo deployment check | Exit 0, accounts.W002 shared-cache warning |
| Missing Brevo key / production sandbox | Correctly blocked with E004 / E005 |

The skipped employee-activation concurrency test requires database row locking
unavailable on SQLite. Run it against PostgreSQL before release. The isolated
runner creates current-model schema, uses temporary media, locmem mail and a fast
test-only password hasher. It does not exercise historical migrations or claim
production concurrency/inbox delivery. Production password hashing is unchanged.

Commands:

```powershell
# From backend
.\venv\Scripts\python.exe qa\auth_email_tests.py
.\venv\Scripts\python.exe manage.py check

# From frontend
node --test src/pages/auth-flows.test.mjs src/components/RegistrationConsent.test.mjs src/api/client.recovery.test.mjs src/api/refreshedSession.test.mjs
npm.cmd run build
```

Check commands during this audit used an explicit provider and in-memory SQLite,
so neither system checks nor tests accessed the business database. Synthetic Brevo
settings used a placeholder key with **no HTTP call**. Invalid/expired/reused-code,
disabled-account, permission and rate-limit errors are passing negative tests.

## Email directories and frontend routes

Normal local file mail: `D:\projects\Bharath Painters Application\backend\.email-output\`.
The actual browser audit generated inspectable fake-recipient `.log` emails in
`backend/.qa-temp/auth-browser-19an29m2/emails/`. Both are ignored private paths,
outside publicly served media. No purchase, domain or SMTP credential is needed
for file mail. These files are test artifacts, not real-delivery evidence.

| Frontend route | Purpose |
|---|---|
| `/register` | Contractor / Painter registration and initial verification |
| `/customer-register` | Customer registration; email remains optional |
| `/verify-email` | Resume registration verification and resend using credentials |
| `/forgot-password` | Lookup, code request/resend/verification and password reset |
| `/login` | Mobile or verified-email sign-in; link to resume verification |
| `/account-security` | Authenticated recovery-email verification/change password |
| `/employee-activation/:token` | In-house employee first password setup |

## Environment and live requirements

Local development uses `DJANGO_DEBUG=true`, `EMAIL_PROVIDER=DJANGO`,
`EMAIL_BACKEND=django.core.mail.backends.filebased.EmailBackend` and
`FRONTEND_URL=http://localhost:5173`. These are safe local defaults when no
explicit overrides exist. Tests use `django.core.mail.backends.locmem.EmailBackend`.

For production Brevo configure backend-only `BREVO_API_KEY`, `EMAIL_PROVIDER=BREVO`,
`BREVO_SANDBOX=false`, a provider-verified `DEFAULT_FROM_EMAIL`, correct HTTPS
`FRONTEND_URL`, `DJANGO_DEBUG=false`, stable `DJANGO_SECRET_KEY`, allowed hosts and
origins. SMTP is optional via existing EMAIL_HOST/PORT/USER/PASSWORD/TLS variables.
Legacy AUTO encrypted providers additionally require stable EMAIL_SETUP_ENCRYPTION_KEY.
Use DJANGO_CACHE_BACKEND/LOCATION for a shared persistent throttle cache. Configure
AUTH_TRUSTED_PROXY_CIDRS with actual proxy networks only; leave empty for direct
connections. No proxy ranges were guessed or live environment values changed.

Outstanding verification/limitations:

- Real authorized-recipient sending, sender authorization and inbox/spam delivery
  must be tested with the deployed provider. Brevo sandbox drops messages and
  never proves delivery or ownership.
- PostgreSQL concurrency, manual browser/device/screen-reader testing and actual
  existing-user sign-in are not claimed by these disposable-fixture tests.
- Generic account responses are protected, but synchronous delivery/hash timing
  is not equalized. Durable queued email remains a further timing-hardening task.
- Existing JWT sessions retain their configured lifetime after password reset;
  changing that would alter existing active-authentication policy.
- Full-page axe has the pre-existing Language/Script selector outside a landmark;
  changed authentication main content passes. Unrelated UI was left unchanged.

## Files touched by this audit

- `backend/accounts/models.py`
- `backend/accounts/auth_email_security.py`
- `backend/accounts/serializers.py`
- `backend/accounts/views.py`
- `backend/accounts/email_setup.py`
- `backend/accounts/tests.py`
- `backend/accounts/test_auth_audit.py` (new)
- `backend/accounts/test_auth_throttles.py` (new)
- `backend/accounts/test_email_setup.py`
- `backend/accounts/test_email_transport.py`
- `backend/config/settings.py` (auth proxy setting)
- `backend/.env.example` (auth proxy setting)
- `backend/jobs/views.py` (employee setup/link auth paths only)
- `backend/jobs/employee_accounts.py` (setup authority only)
- `backend/qa/auth_email_tests.py`
- `backend/qa/auth_email_browser_server.py`
- `frontend/src/pages/Login.jsx`
- `frontend/src/pages/Register.jsx`
- `frontend/src/pages/CustomerRegister.jsx`
- `frontend/src/pages/InHouseEmployeeActivation.jsx`
- `frontend/src/pages/auth-flows.test.mjs`
- `frontend/qa_auth_real_api_check.py`
- `frontend/qa_auth_ui_check.py`
- `frontend/qa_auth_employee_api_check.py` (new)
- This report and generated auth screenshots/`ui-audit.json` in the evidence folder.

The working tree already contained extensive earlier changes. This list describes
this audit's scope, not all repository changes against HEAD. No unrelated earlier
files were reverted. [Brevo API acknowledgement reference](https://developers.brevo.com/reference/send-transac-email)
and [sandbox reference](https://developers.brevo.com/docs/using-sandbox-mode).
