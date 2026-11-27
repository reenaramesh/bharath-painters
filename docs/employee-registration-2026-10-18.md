# Employee accounts and compact directory — 18 October 2026

Employee registration is derived from password readiness and is separate from employment status and identity verification. The directory uses adjacent registration and resend icons with accessible names and tooltips. Profiles show the full account status.

Verified contractors can generate a seven-day setup link for their own active, verified, unregistered in-house employee. Copy and WhatsApp sharing require a user action. Once the employee sets a password, setup links stop working and resend is unavailable; recovery continues through Forgot Password. Issuance and activation lock the employee identity before the membership to avoid a concurrent setup/resend deadlock.

Employee creation includes registered Painter search by name, mobile or Bharath ID, with at least three characters and up to 20 results. Selection fills existing name, mobile, experience and skills while preserving employment fields already entered. Saving uses the existing account-linking endpoint and preserves the painter's password and profile. Already-linked results open the employee profile. Lookup exposes only the requesting contractor's membership information.

Search labels are shortened to “Search employees” in the directory, attendance and payroll. Placeholders use smaller text. Employee ID columns are hidden below 768px and retained on desktop and in profiles. The directory's Blood group column is removed; the form/profile field remains available. Mobile tables retain contained horizontal scrolling.

Implementation adds derived API fields and two endpoints; no schema migration is required. Existing workspace changes are preserved. Test writes use a disposable PostgreSQL cluster and separate test databases; the business database is not migrated or populated by these checks.

## Verification

- Backend: 42 focused activation, identity, employee workflow/history and workforce tests passed, including a deterministic concurrent setup/resend regression. The new concurrency test reproduced an `OperationalError` before the locking fix and passed after it.
- Frontend: 220 web tests and 8 contract tests passed; scoped typecheck, lint (warnings remain) and production build passed for this change.
- Browser: the actual React/Django/PostgreSQL employee journey passed in 100.475 seconds. It covers search error/retry, existing-account selection/linking without duplicate users, circular directory icons, 12px placeholders, mobile ID hiding, directory/profile link generation, copy/regenerate, Escape/focus restoration, password validation/setup, used-link rejection, registration refresh and the four attendance/payroll sections. Screenshots were captured at 360, 390, 430, 768 and 1440 pixels; no page overflow or unhandled page errors were recorded.
- Security: focused read-only review confirmed ownership checks, registered password preservation, scoped lookup and the corrected lock order. No remaining findings in that review.

Reproduction: start the disposable cluster with `qa/application_audit_run.py postgres-start`, then run the focused backend labels through that guarded runner. The native Python Playwright journey is `qa/employee_accounts_check.py --test __main__.EmployeeAccountBrowserTests` using the QA virtual environment. It starts/stops its own Vite on 5187 and routes API traffic to Django's isolated live test server. Stop the audit cluster after testing.

Evidence is stored under ignored `output/employee-registration/`. Do not share activation URLs or the disposable database connection file.
