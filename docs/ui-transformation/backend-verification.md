# Backend regression verification

Verified 2026-10-29 for the premium UI rollout. Backend source, configuration, migrations, deployment settings, user settings, authentication settings and existing data were not edited by this verification task. No push or deployment was performed.

## Result

- Exit code: 0.
- Discovered and ran: 180 tests.
- Passed: 179; skipped: 1; failures: 0; errors: 0.
- Django reported runtime: 88.371 seconds.
- Skip: `quotations.test_customer_connections.GlobalCustomerConcurrencyTests.test_parallel_customer_creation_returns_one_customer_and_existing_contact` is explicitly PostgreSQL-only; the runner used SQLite in memory.
- The logged `RuntimeError: Simulated write failure` is deliberately injected by `jobs.test_employee_workflow.EmployeeWorkflowTests.test_failure_rolls_back_existing_and_new_days` to verify rollback. It is not a failing test.
- Forbidden, Bad Request, Not Found, Conflict and throttling log lines are exercised negative API cases; final unittest status is `OK (skipped=1)`.

Raw merged PowerShell output: `qa/premium-ui/backend-tests.txt`. PowerShell represents native stderr progress with a `NativeCommandError` wrapper at the start of this log; the actual process completed successfully.

## Isolation reviewed before execution

Read `backend/qa/auth_email_tests.py` before launching. All 15 test-label files below were checked to exist. The existing `backend/venv/Scripts/python.exe` was used. No `AUTH_QA_*` environment variables were present, so the runner selected `sqlite:///:memory:`. It disables dotenv loading, sets a synthetic signing secret, uses local-memory email and cache, clears throttle cache per test, puts media inside a temporary private directory and disables migrations in favor of a temporary current-model schema. No bare `manage.py` command or real database was used. This verifies current-model API behavior, not historical data migrations or PostgreSQL concurrency.

## Command

Run from repository root in Windows PowerShell:

```powershell
& 'backend/venv/Scripts/python.exe' 'backend/qa/auth_email_tests.py' accounts.test_menu_visibility accounts.test_auth_audit accounts.test_auth_throttles accounts.test_auth_email_workflows accounts.test_profile_dashboard application_analytics.tests application_analytics.test_behavior billing.test_phase1_permissions billing.test_standalone_revenue jobs.test_employee_identity_integration jobs.test_booking_read_permissions jobs.test_attendance_earning_postings jobs.test_employee_workflow quotations.test_property_contacts quotations.test_customer_connections *> 'qa/premium-ui/backend-tests.txt'
```

## Covered contracts

- Menu visibility persistence by role and authentication requirements.
- Authentication audit, account identity, recovery, registration, challenge validity, rate limits and profile/dashboard/media behavior.
- Analytics event validation, reporting, behavior timelines, admin-only access, private response caching and exports.
- Invoice/payment permission scopes, revenue and receipt idempotency.
- Employee identity, membership access, booking read permissions, attendance approval, earning postings and payroll workflows.
- Property contact permission scopes, invitations, customer connections and contractor/customer isolation.

No backend fixes were needed or made. This is focused regression coverage and does not establish visual frontend quality or live deployment behavior.
