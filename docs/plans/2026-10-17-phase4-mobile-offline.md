# Phase 4 Expo Mobile and Offline Field Mode Plan

## Goal

Complete the existing Expo Contractor and Painter workflows and strengthen the existing SQLite offline queue for room/surface measurement input and attendance submissions, while preserving the current API, permissions, salary/quotation calculations, Phase 2 migration state, and unrelated Phase 3 work.

## Constraints

- Work only in `mobile/` plus this plan/report documentation.
- Preserve all pre-existing modified and untracked files.
- Reuse existing Django routes and role permissions; do not add or apply Django migrations.
- Keep server-side calculation, approval, attendance validation, and wage posting authoritative.
- Offline changes remain visibly pending until server acceptance; conflicts require review.

## Steps

1. Capture Expo typecheck, unit-test, and Android export baseline; inventory existing workflows and API contracts.
2. Add focused tests for queue identity, dependency ordering, retry backoff, authorization expiry, permanent failures, and measurement parent resolution.
3. Extend SQLite schema compatibly for mutation IDs, dependencies, base revision, retry timing, timestamps, and saved server results; preserve old queue rows.
4. Enable offline room plus dependent surface capture and safe synchronization; retain existing formulas and server permission checks.
5. Queue painter/contractor attendance with stable mutation identity and role-specific review paths; keep submission distinct from approval.
6. Verify existing Contractor/Painter navigation and workflows, correct only Phase 4 gaps, and check 360/390/430-width behavior through responsive Expo layout constraints.
7. Run targeted tests, typecheck, Android export, and relevant backend contract tests without applying migrations or deploying; document device-only tests that remain.

## Review points

- Before coding: current tree is dirty and must be preserved.
- Before offline sends: confirm existing server idempotency contract and deployed-schema compatibility.
- Before completion: report unverified Android hardware flows and any dependence on pending Phase 2 schema activation.
