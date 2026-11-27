# Controlled Brevo delivery — prepared, not enabled

User-designated approved sender and sole test inbox: **bharathapps26@gmail.com** (same address for both). No real Brevo request or message has been made. No local `.env`, Render/Vercel setting, existing account, password or production database was changed. No commit, push or deployment occurred.

Phase 4 and Phase 5 authentication reports and changed-file manifests were reviewed. No Phase 6 authentication report was found in this repository; it cannot be treated as verified evidence. Hosted settings and the claimed approved sender status have not been independently inspected. The existing adapter verifies that exact sender is active in the configured Brevo account before every actual send.

## How the safety gates work

The existing `accounts.email_setup.send_configured_email` remains the only Brevo sender. No second OTP implementation or new API/database contract was introduced. Tokens, expiry, current-user/email/password binding, one-time reset, cooldowns and rate limits are retained.

Controlled mode requires **public email off**, explicit `BREVO` transport, live opt-in, sandbox off and exactly one bare Gmail address. Alternate addresses, dot/plus aliases, display names and comma-separated recipients are not expanded or accepted as the designated inbox. It never redirects another customer's OTP to the test inbox: a disallowed recipient is rejected without sending. An accidentally enabled `AUTH_EMAIL_ENABLED=true` fails controlled configuration closed.

Only the fixed harmless command purpose is allowed initially. `BREVO_TEST_OTP_ENABLED=true` separately permits registration, recovery-email verification and password-reset purposes, still only to the exact inbox. Other purposes stay blocked. Public recovery responses remain generic; eligibility is resolved by the existing private queue worker.

Controlled mode automatically sets Django's ordinary backend to `accounts.controlled_email_backend.EmailBackend`, which **raises and sends nothing**. This blocks support/admin/third-party direct Django mail from bypassing the allowlist. This is an intentional outgoing-mail lock, not a delivery fallback. Brevo HTTPS calls continue through the existing adapter. Do not override the backend programmatically or operate alternate release versions/processes outside these gates during testing.

## Environment values — keep disabled until separately approved

Backend only; no email variable belongs in Vercel or a `VITE_` name.

| Variable | Current safe value | Approved harmless-test value | After confirmed delivery + OTP approval |
|---|---|---|---|
| `EMAIL_PROVIDER` | Existing local `DJANGO`; production explicit `BREVO` | `BREVO` | `BREVO` |
| `AUTH_EMAIL_ENABLED` | `false` in production | **`false`** | **`false`** |
| `BREVO_CONTROLLED_TEST_ENABLED` | `false` | `true` | `true` |
| `BREVO_TEST_RECIPIENT` | Empty | `bharathapps26@gmail.com` | Same exact address |
| `BREVO_TEST_OTP_ENABLED` | `false` | **`false`** | `true`, only after separate confirmation |
| `BREVO_LIVE_ENABLED` | `false` | `true` | `true` |
| `BREVO_SANDBOX` | `false` with live send off | **`false`** | **`false`** |
| `BREVO_API_KEY` | No new real key configured here | `<backend environment secret>` | Same backend secret |
| `DEFAULT_FROM_EMAIL` | Existing value | `Bharath Painters <bharathapps26@gmail.com>` | Same |
| `EMAIL_TIMEOUT` | `15` | `15` | `15` |
| `PASSWORD_RECOVERY_DELIVERY_MODE` | Production `queued` | `queued` | `queued` |
| `EMAIL_BACKEND` | Local files / production existing setting | Automatically locked to `accounts.controlled_email_backend.EmailBackend` | Same automatic lock |

`EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`, TLS/SSL SMTP options are **unused by the Brevo HTTPS transport**. No SMTP password or Gmail app password is required by this adapter. Preserve existing secrets and configuration rather than copying placeholder values over them.

No custom domain is required to prepare this controlled test. Brevo documents that free-email senders can be rewritten to a compliant sending address, so Gmail may show a Brevo-managed From domain even though the API request used the exact approved Gmail sender. Do not alter the approved sender to guess that rewritten address. Active sender status and API acceptance still do not guarantee inbox placement. See [Brevo sender requirements](https://help.brevo.com/hc/en-us/articles/14925263522578-Comply-with-Gmail-Yahoo-and-Microsoft-s-requirements-for-email-senders).

## Local Django steps — only after explicit send/configuration approval

Use a local/disposable test database or approved staging fixture; never set `DATABASE_URL` to production for local tests. Keep `DJANGO_DEBUG=true`, `FRONTEND_URL=http://localhost:5173`, and existing working local database/cache settings. Production guards still apply when DEBUG is false. Do not rotate Django/encryption keys.

In a private PowerShell process, set the harmless-test column above. Example **for later authorized execution**, not run by this task:

```powershell
$env:EMAIL_PROVIDER = 'BREVO'
$env:AUTH_EMAIL_ENABLED = 'false'
$env:BREVO_CONTROLLED_TEST_ENABLED = 'true'
$env:BREVO_TEST_RECIPIENT = 'bharathapps26@gmail.com'
$env:BREVO_TEST_OTP_ENABLED = 'false'
$env:BREVO_LIVE_ENABLED = 'true'
$env:BREVO_SANDBOX = 'false'
$env:DEFAULT_FROM_EMAIL = 'Bharath Painters <bharathapps26@gmail.com>'
$env:EMAIL_TIMEOUT = '15'
$env:PASSWORD_RECOVERY_DELIVERY_MODE = 'queued'
$env:FRONTEND_URL = 'http://localhost:5173'
# Hidden input; do not paste the key into chat, source, history or command arguments.
$brevoTestKey = Read-Host 'Backend Brevo API key' -AsSecureString
$env:BREVO_API_KEY = [System.Net.NetworkCredential]::new('', $brevoTestKey).Password
```

From `backend`, first run the local-only readiness check:

```powershell
.\venv\Scripts\python.exe manage.py send_controlled_brevo_test
```

It reports `DRY_RUN`, makes zero provider requests and does **not** prove the key/sender/delivery is valid. The command has no arbitrary `--to`, body or subject option.

Only after explicit approval to send **one** real harmless message:

```powershell
.\venv\Scripts\python.exe manage.py send_controlled_brevo_test --confirm-send
```

This makes an active-sender GET, then at most one send POST. It sends no OTP, password or link, and changes no account. It writes a safe JSON receipt to stdout with `status`, `provider`, `http_status`, `message_id` and fixed `error_code`; retain that receipt privately with its timestamp. The existing `EmailDeliveryLog` stores ACCEPTED/FAILED diagnostics but has no message-ID field; no migration was added. No secrets, email body, code or raw provider error are printed.

Stop/restart Django with the intended process environment before testing its forms. A different already-running terminal/server does not automatically inherit these variables. End the private test process and remove the key afterward (`Remove-Item Env:BREVO_API_KEY`; `$brevoTestKey = $null`). Do not turn off controlled mode while leaving public email enabled.

## Render steps — prepared only, no dashboard change or deployment performed

1. Review/isolate this release from the existing large dirty tree before any future authorized push/deployment. This task authorizes neither. Preserve existing database, storage, Django/encryption keys, roles and accounts.
2. After separate deployment/configuration approval, set the harmless-test column on the **existing backend service only**. Use Render's secret environment input for `BREVO_API_KEY`; do not use command-line arguments, Git, build output or Vercel. Updating Render variables can restart/redeploy a service, so do not save changes before that approval.
3. Preserve `DJANGO_DEBUG=false`, exact `DJANGO_ALLOWED_HOSTS`, `BHARATH_PUBLIC_BACKEND_URL`, public HTTPS `FRONTEND_URL`, matching CORS/CSRF origins, secure cookies and proxy policy. Preserve private persistent PostgreSQL and the shared Redis required by Phase 5. Example frontend origin in the repository is `https://bharath-painters-chi.vercel.app`; actual hosted ownership/settings remain unverified.
4. Run the approved release checks (`python manage.py check --deploy`, `python manage.py migrate --check`, `python manage.py check_auth_infrastructure`) before startup. This feature has **no new migration**, but the existing Phase 5 queue table `accounts.0039_password_recovery_request` must be present for recovery. Never blindly apply unrelated pending migrations.
5. Use the backend's authorized private shell: `python manage.py send_controlled_brevo_test` (dry run), then separately approved `python manage.py send_controlled_brevo_test --confirm-send`. Do not run this during build/start or schedule it. Each invocation with confirmation is a new message; no automatic retry is performed.
6. After message delivery and separate OTP approval, enable only `BREVO_TEST_OTP_ENABLED=true` while keeping public email off. The existing `python manage.py process_auth_emails` private worker must use the same release/environment/database. A one-off `--once` processes at most one due queue item, which may be an older request. Do not provision a paid worker automatically. Avoid running a mixed deployment whose older processes bypass controlled mode.
7. Vercel needs **no Brevo variables or frontend code change**. Its existing `VITE_API_URL=https://<actual-api-host>/api` must match the approved backend; keep all provider credentials backend-only.

## Acceptance, delivery and failures

- **ACCEPTED:** Brevo's HTTP 201 and a validated nonempty message ID were received. This only establishes request acceptance. No delivered/opened status is invented.
- **DELIVERED:** Confirm the delivered event in Brevo's Transactional → Logs, filtering by the exact recipient/time or message ID, then inspect Gmail Inbox/Spam/All Mail. A receiving-server delivery event does not by itself establish inbox placement or that the user read it.
- **FAILED:** Configuration, recipient, purpose or sender checks can block the message before POST. Sender lookup HTTP 401/403 reports `SENDER_LOOKUP_UNAUTHORIZED`; other non-200 results report `SENDER_LOOKUP_REJECTED`; malformed successful responses report `SENDER_LOOKUP_INVALID_RESPONSE`. These receipts include the lookup HTTP status and no send POST occurred. `SENDER_NOT_VERIFIED` means a valid sender list lacked an active exact match. After a successful preflight the lookup status is cleared, so a send timeout cannot incorrectly report GET 200 as send acceptance.
- **Acceptance unknown:** `PROVIDER_TIMEOUT` or a connection error during POST may occur **after Brevo accepted**. The existing log schema labels transport failures FAILED; this must not be interpreted as proof of non-delivery. Inspect Brevo/Gmail before manually retrying. A database/audit failure after provider acceptance can also leave no receipt. Never automatically resend just because the command exited with an error.

Common diagnostics: `CONTROLLED_MODE_DISABLED`, `CONTROLLED_CONFIG_INVALID`, `LIVE_DELIVERY_DISABLED`, `EMAIL_CONFIG_INVALID`, `RECIPIENT_NOT_ALLOWLISTED`, `CONTROLLED_PURPOSE_DISABLED`, `SENDER_LOOKUP_UNAUTHORIZED`, `SENDER_LOOKUP_REJECTED`, `SENDER_LOOKUP_INVALID_RESPONSE`, `SENDER_NOT_VERIFIED`, `PROVIDER_REJECTED`, `PROVIDER_INVALID_RESPONSE`, `PROVIDER_TIMEOUT`, `PROVIDER_UNAVAILABLE`. HTTP 401/403 may indicate a key/permission/account or IP-security issue, 429 throttling/quota, 5xx a provider problem; inspect Brevo privately rather than logging raw responses.

Use [Brevo transactional logs](https://help.brevo.com/hc/en-us/articles/360021533839-Manage-your-transactional-logs-and-email-previews) and the [transactional send API contract](https://developers.brevo.com/reference/send-transac-email). OTP previews are sensitive: do not share screenshots or paste codes into chat/logs.

## Verifying a real OTP after delivery is confirmed

This step remains pending separate authorization. Prefer a local/disposable or approved staging test account. Registration creates an account and password reset changes a password; do not run these actions on existing production records without that explicit scope.

1. Set `BREVO_TEST_OTP_ENABLED=true` only after confirming the harmless message in Brevo logs **and Gmail**. Keep `AUTH_EMAIL_ENABLED=false`, controlled mode on and the same single inbox. Restart the web and private worker with matching settings.
2. In `/register` or `/customer-register`, use the exact allowlisted email on an approved new test account. Existing OTP verification/resend screens remain unchanged. Take the most recent code from Gmail, enter it into the app, and confirm verification. Do not paste it into a URL or chat. A form may retain an account created before a mail failure; use `/verify-email`/resend instead of creating duplicates.
3. For recovery-email ownership, use `/account-security` on the approved test account, enter the exact allowlisted address and verify the Gmail code. This must precede recovery if that account lacks a verified recovery email.
4. In `/forgot-password`, use the approved account's registered mobile and role, request the code and keep the page/challenge open. The private queue worker must process it. Enter the Gmail code, choose a valid new password, then confirm the old password fails and the new one works. Repeat-use/expired codes must remain rejected. Resend obeys the existing cooldown and hourly policy; only the newest usable code should be entered.
5. Test a different recipient only with offline mocks; do not create/change production accounts as a negative test. Automated allowlist tests already establish that another address never reaches the provider.

## Stop / rollback

Set `BREVO_TEST_OTP_ENABLED=false`, `BREVO_LIVE_ENABLED=false`, `BREVO_CONTROLLED_TEST_ENABLED=false`, and keep `AUTH_EMAIL_ENABLED=false`; stop the controlled worker as appropriate. Restart the affected processes only after approval. Locally restore `EMAIL_PROVIDER=DJANGO` and the file backend for normal non-sending development. Preserve all account/database records and stable keys. No migration rollback or password/account rewrite is required.

## Remaining blockers

- Live sending, production environment changes and deployment have not been approved or performed. Actual Brevo key/account/sender/API acceptance, quota, logs and Gmail delivery remain unverified.
- Real Render/Vercel values, shared Redis network/TLS/cross-instance limits and proxy handling remain Phase 5 operational gates.
- A private recovery worker with matching settings and the existing queue migration is required. No paid resource was provisioned.
- A custom authenticated sending domain is deferred; Gmail sender rewriting/deliverability must be observed in the controlled test. No public email rollout is authorized by this feature.
- A restored production-backup staging rehearsal and manual role/mobile tests remain pending. Automated evidence is distinct from real inbox delivery.

Verification results and exact changed files are recorded in `controlled-brevo-verification-2026-10-25.md` and `controlled-brevo-changed-files-2026-10-25.txt`.
