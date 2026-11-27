# Authentication emails — 25 October 2026

## Behaviour and audit

The existing `BharathUser.recovery_email*`, `PasswordResetOTP` and account routes
are reused. No schema migration, account rewrite, role change or JWT change.
Business identity/badge verification remains separate from email ownership.
Existing mobile/password sign-in remains available; verified email enables email
sign-in and password recovery. Customer registration keeps email optional.

Completed paths:

- Contractor/painter registration sends an expiring email code.
- Customer registration also verifies email when one was supplied.
- Resend replaces the previous registration code; cooldown and hourly/IP limits
  apply. Verification can be resumed from **Verify your email** on sign-in.
- Forgot-password lookup/request use generic responses for eligible, unknown,
  disabled and unverified accounts. No email, ID or development code is disclosed.
- A signed challenge envelope contains only the submitted identity, issue time
  and randomness. Existing integer challenges remain accepted for compatibility.
- OTP verification issues a signed reset token bound to the current password
  through a keyed digest. Reset rechecks active status and verified email, expires
  with the OTP record, and atomically consumes the session once.
- Password validators apply to new registrations as well as password changes.
- Invalid challenge types return controlled errors. User rows are locked before
  OTP rows, and recovery-address uniqueness conflicts return controlled errors.
- An old registration code cannot replace a recovery email verified later.

Defaults remain six digits, ten-minute expiry, five wrong attempts, sixty-second
resend delay and five issued codes per account/purpose/hour. Existing admin OTP
policy settings remain usable. IP limits cover lookup, request, verify, confirm,
login and registration. Production needs a shared cache across workers.

## Local development: no purchase or real email

With `DJANGO_DEBUG=true`, the default transport writes private email files to
`backend/.email-output/`. This directory is ignored by Git and is outside media.
Existing environment overrides can be explicitly replaced in PowerShell:

```powershell
cd 'D:\projects\Bharath Painters Application\backend'
$env:DJANGO_DEBUG='true'
$env:EMAIL_PROVIDER='DJANGO'
$env:EMAIL_BACKEND='django.core.mail.backends.filebased.EmailBackend'
$env:FRONTEND_URL='http://localhost:5173'
.\venv\Scripts\python.exe manage.py runserver
```

Inspect the newest `.log` in `.email-output` and enter its code in the app. Do not
share these files: they contain temporary authentication secrets. The React app
does not display codes returned from development APIs or store reset passwords
and tokens in browser storage.

## Provider selection

- `DJANGO`: uses `EMAIL_BACKEND` and `DEFAULT_FROM_EMAIL`.
- `SMTP`: explicitly uses Django SMTP with the existing server SMTP variables.
- `BREVO`: uses HTTPS `https://api.brevo.com/v3/smtp/email`; only the backend reads
  `BREVO_API_KEY`. Never define a `VITE_` variable for this key.
- `AUTO`: preserves the existing active admin Django/Resend/SendGrid setup.

`BREVO_SANDBOX=true` sends the documented JSON sandbox header when testing API
format in development. Brevo drops the message. The adapter records `SANDBOX_ONLY`
and returns false, so no usable authentication OTP is presented as delivered.
Public production registration rejects development backends and sandbox before
creating an account. Runtime sending and deployment checks also reject them.

Provider acceptance is recorded as `ACCEPTED`, never as inbox delivery. Audit
records contain fixed failure codes, not credentials, message bodies or responses.

## Verification results

Fresh independent checks on the final source:

- 101 backend tests passed: new workflow/transport coverage plus existing auth,
  registration, invitations, legal consent and admin email setup regressions.
- 23 frontend tests passed: 13 auth component flows, 2 consent and 8 HTTP/session
  regression checks. React's existing test renderer emits deprecation notices.
- Targeted auth lint passed; production React build passed (2290 modules).
- Real Chromium workflow against a disposable Django server and file mail passed:
  customer registration, leave/reload, resume verification from sign-in, delivered
  file code, recovery/resend, wrong code, reset, token-reuse rejection, old-password
  rejection and verified-email/new-password sign-in to the customer dashboard.
- Mocked UI checks covered six states at 360, 390, 768 and 1440px, keyboard focus,
  overflow and axe inside the auth main landmark. Screenshots and computed styles
  are in `docs/previews/auth-ui-2026-10-25/`. Full-page axe identified the existing
  Language/Script selector outside a landmark; auth content passed.
- Security review found no Critical/High issues in the scoped changes. The old
  registration-code/recovery-address conflict found during review was repaired.

Backend command (from `backend`):

```powershell
.\venv\Scripts\python.exe qa\auth_email_tests.py accounts.test_auth_email_workflows accounts.tests accounts.test_email_setup accounts.test_email_transport accounts.test_linked_registration_consent
```

The runner uses an ephemeral SQLite schema from current models, locmem email,
private temporary media and a fast test-only hasher. It clears throttle cache
between independent test cases while retaining state within each case. It does
not test historical migrations or write the application's business database.

Frontend commands (from `frontend`):

```powershell
node --test src/pages/auth-flows.test.mjs src/components/RegistrationConsent.test.mjs src/api/client.recovery.test.mjs src/api/refreshedSession.test.mjs
npm.cmd run build
npx.cmd oxlint src/pages/Register.jsx src/pages/CustomerRegister.jsx src/pages/ForgotPassword.jsx src/pages/Login.jsx src/pages/VerifyEmail.jsx src/components/RegistrationEmailVerification.jsx src/utils/authFlow.js src/pages/auth-flows.test.mjs
```

Reproducible real browser check: start `backend/qa/auth_email_browser_server.py`
with backend Python, note its temporary email directory, run Vite locally, then
run `frontend/qa_auth_real_api_check.py --email-dir <directory>` using the QA
Python environment with Playwright. The server is loopback-only, uses a disposable
database and overrides rate limits solely for repeated browser checks; normal
application rate limits are exercised by the backend suite. All temporary users,
passwords and codes belong only to that fixture.

## Remaining live requirements and limitations

1. Configure a real server provider. For Brevo set `EMAIL_PROVIDER=BREVO`, backend
   `BREVO_API_KEY`, `BREVO_SANDBOX=false` and a Brevo-verified `DEFAULT_FROM_EMAIL`.
   For SMTP configure the existing host/port/TLS and valid provider credentials.
2. Set production `DJANGO_DEBUG=false`, stable `DJANGO_SECRET_KEY`, correct HTTPS
   frontend/host/origin settings, and a shared persistent throttle cache. Existing
   encrypted legacy provider keys also need stable `EMAIL_SETUP_ENCRYPTION_KEY`.
3. Run production deployment checks and an authorized real recipient test, inspect
   delivery logs and inbox/spam. Nothing in this batch proves live inbox delivery.
   Sender/domain verification and reputation requirements depend on the provider.
4. Request/verification responses hide account eligibility, but synchronous email
   and password hashing are not timing-equalized. A durable asynchronous delivery
   queue would be needed for stronger timing resistance. Existing issued JWT
   sessions retain their previous lifetime after password reset.

No push, commit, migration against business data or deployment was performed.
Unrelated pre-existing working-tree changes were preserved. The exact scoped file
manifest is `docs/auth-email-changed-files-2026-10-25.txt`.

The disposable backend server was stopped. Tool policy rejected recursive removal
of its two generated `bharath-auth-browser-*` folders in Windows Temp; their fake
accounts and local code emails remain there. They contain no business data or
live email credentials.

Provider references: [Brevo transactional email](https://developers.brevo.com/docs/send-a-transactional-email)
and [Brevo sandbox mode](https://developers.brevo.com/docs/using-sandbox-mode).
