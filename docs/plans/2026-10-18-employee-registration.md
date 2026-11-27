# Employee Registration Implementation Plan

> Execute inline using executing-plans; use test-driven-development and verification-before-completion. The current feature branch contains required uncommitted work: snapshot touched files and preserve it in place.

**Goal:** Show employee registration, resend setup links, and search/link registered Painters during employee creation.

**Architecture:** Add a small employee-account API/helper module; keep existing create/link and activation consumption endpoints. Add reusable registration/share and registered-search components to existing screens. All response changes are additive and require no migration.

**Tech stack:** Django REST, React/Vite, node:test, Python Playwright, isolated PostgreSQL.

## Task 1 — Backend contracts and regressions
- [ ] Snapshot touched files under ignored `output/employee-registration/`.
- [ ] Add failing API tests for list/detail registration metadata, resend/expiry/use-once, owner/role/removed/disabled/registered rejection, bounded verified registered lookup and duplicate-free existing-account linking.
- [ ] Run tests through `qa/application_audit_run.py backend jobs.test_employee_account_links --name employee_registration --keepdb`; observe red, then add helpers, endpoint classes and URLs. Add derived metadata through `team_member_data` without altering existing fields.
- [ ] Reuse seven-day signed activation payloads and password validation; lock identity/membership before issuing links and preserve credentials. Run the new cases plus activation/identity/workforce regressions to green.

## Task 2 — Employee UI
- [ ] Add failing pure helper tests for truthful registration display and profile prefilling without overwriting employment fields; run `node --test src/utils/employeeAccount.test.mjs`.
- [ ] Implement registration badges and a shared activation dialog with copy, user-initiated WhatsApp, regenerate, failure/retry and existing dialog focus handling. Wire list/profile and refresh on return.
- [ ] Add debounced/cancelled registered Painter search to creation. Disable selection of already-linked employees in favor of an employee link. Preserve manual creation, custom fields and the current existing-account submit endpoint.

## Task 3 — Verification and review
- [ ] Run frontend utility/page tests, lint, scoped typecheck and production build. Run focused Django activation, identity, employee workflow/profile/history and new account-link tests on disposable PostgreSQL.
- [ ] Add/run native Python Playwright journeys using actual Vite, Django and disposable PostgreSQL. Verify search → selection → remaining employment details → single linked account; resend from directory/profile → password setup → Registered; unavailable actions for registered/removed employees, errors and retry, keyboard dismissal and phone widths 360/390/430 plus 768/1440.
- [ ] Inspect screenshots and console errors. Dispatch a security reviewer for ownership, registration filtering, link issuance and preservation of existing passwords. Address blocking findings and rerun affected checks.
- [ ] Stop the disposable cluster, record exact results and changed files. No business-data migrations, push or deployment.
