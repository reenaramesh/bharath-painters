# Local .env startup repair

Current status: **PASS — local environment resolves and controlled-email DRY-RUN succeeds**.

Follow-up correction: on the user's request to check the error, confirmed the invalid local EMAIL_TIMEOUT and changed only that field to 15 in the ignored backend/.env. Compared parsed values before/after: every other setting was unchanged. The actual manage.py send_controlled_brevo_test command (no confirmation flag) then passed. Boolean checks: email_provider_is_brevo=true; controlled_test_enabled=true; brevo_api_key_configured=true; public_email_disabled=true; otp_test_disabled=true. No provider requests, real email, production environment change, push or deployment occurred. The local secret file remains uncommitted and ignored.

The following records the initial loader-repair investigation, before that local timeout correction:

Root cause: manage.py only selects config.settings; settings previously read os.environ without loading backend/.env. No existing python-dotenv/django-environ loader or dependency was present. WSGI/ASGI select the same settings module.

Small runtime fix: add python-dotenv==1.2.4 and load the exact BASE_DIR/.env before settings are read, with override=False and UTF-8 BOM handling. Existing OS values, including empty/false values, take precedence. Skip loading completely on Render or when the process explicitly sets DJANGO_DEBUG=false. No manage.py/WSGI/ASGI change is needed. The real .env was not modified.

Automated test runners disable local dotenv loading; synthetic default-settings tests are isolated from the developer's real secret file. No Brevo gate, token, rate limit, account, API or production environment setting was changed.

Evidence:
- Six synthetic settings tests passed, including CWD-independent loading, UTF-8 BOM, OS precedence, Render/production isolation, absent file and explicit loading disable. Before the fix, the loading regression failed. Logs: output/local-dotenv-red.txt and output/local-dotenv-tests.txt.
- Authentication regressions: 208 run, 204 passed, four PostgreSQL-only skips, zero failures. Log: output/local-dotenv-auth-regression.txt. No new PostgreSQL/browser/frontend tests were needed for this settings-loader-only change.
- Git confirms backend/.env and backend/.email-output are ignored and untracked. No secret values were printed or committed.
- Actual local values read before the startup error: email_provider_is_brevo=true; controlled_test_enabled=true; brevo_api_key_configured=true; public_email_disabled=true; otp_test_disabled=true. Full settings initialization did not finish.
- Ran the actual manage.py send_controlled_brevo_test subprocess with no confirmation flag. Startup stopped because EMAIL_TIMEOUT is not a valid integer. Raw exception content was captured privately and not displayed, since it includes configuration values. No network request or message occurred.

Required local configuration correction: set EMAIL_TIMEOUT=15 in the ignored backend/.env, or provide a valid intentional OS EMAIL_TIMEOUT value. The file's current value has deliberately not been reproduced or rewritten here. Then rerun the DRY-RUN command only. This report is not approval for --confirm-send.

Files changed in this task:
- backend/config/settings.py
- backend/requirements.txt
- backend/qa/test_local_environment.py
- backend/qa/auth_email_tests.py
- backend/qa/auth_email_browser_server.py
- backend/qa/auth_postgres_tests.py
- backend/accounts/test_email_transport.py
- backend/accounts/test_controlled_brevo.py
- docs/local-dotenv-startup-2026-10-25.md

No production data/account modification, live email, .env edit, push or deployment occurred.
