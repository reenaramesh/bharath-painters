# Controlled Brevo delivery implementation plan

**Goal:** Prepare one-recipient real-email testing without sending or changing deployed settings.

**Architecture:** Extend the existing transport with a fail-closed single Gmail recipient gate. Keep `AUTH_EMAIL_ENABLED=false`; require explicit controlled mode, Brevo live opt-in, active exact sender, and a separate OTP gate. A private command uses the same transport and returns a sanitized acceptance receipt. No new token system or database migration.

**Scope:** Settings, existing email transport/checks/recovery guard, one management command, focused tests and operator documentation. Existing dirty changes stay intact. No live HTTP provider requests, real email, account changes, commit, push or deployment.

- [x] Write and reproduce failing transport, allowlist, command and OTP integration tests using mocked Brevo and disposable databases.
- [x] Implement strict single-address validation, controlled-purpose enforcement, sanitized acceptance/error receipt and default-off environment settings.
- [x] Integrate controlled OTP readiness into existing public configuration and queued recovery without exposing account eligibility.
- [x] Add dry-run-first `send_controlled_brevo_test --confirm-send` command; no arbitrary recipient/body flags.
- [x] Run SQLite/PostgreSQL auth regressions, deployment guard matrix, system/migration checks and frontend auth tests/lint/build.
- [x] Obtain independent read-only security review; fix findings and retest.
- [x] Document local/Render staged setup, designated sender/inbox, delivery-log checks, OTP steps and rollback. Record missing Phase 6 report and unverified hosted/provider status.

Actual deployment/configuration, real message sending and live OTP/account changes remain unexecuted and require explicit user approval.
