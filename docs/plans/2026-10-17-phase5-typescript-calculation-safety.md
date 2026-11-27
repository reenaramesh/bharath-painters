# Phase 5 Staged TypeScript and Calculation Safety Plan

> **For agentic workers:** Execute each task in sequence with test-first checks. Preserve the existing dirty workspace and keep the Git index untouched.

**Goal:** Add strict, incremental type safety to the web application's critical measurement, quotation, finance, workforce, project, API, and offline boundaries without changing business formulas or screen workflows.

**Architecture:** Extend the existing shared contract module using backend serializer/model evidence, then add small runtime parsers for untrusted API payloads and typed declarations/JSDoc for selected JavaScript calculation and persistence modules. A focused TypeScript configuration will check only these critical boundaries while leaving legacy JSX modules operational.

**Tech Stack:** TypeScript 7, Vite 8, Node's test runner, existing JavaScript utilities, Django REST Framework serializers as contract source.

---

## Baseline inventory

- `frontend/src/types/contracts.ts` already defines a small set of request/response types; `frontend/tsconfig.contracts.json` checks only that file and `frontend/package.json` exposes `typecheck:contracts`.
- Critical existing utility modules are `quotationPricing.js`, `measurementRecords.js`, `invoiceSavePayload.js`, and `offlineOperationQueue.js`; each has relevant Node tests.
- `frontend/src/api/client.js` is the shared Axios client. Runtime error normalization should be an additive adapter and must preserve refresh behavior and response bodies.
- Django serializer evidence is in `backend/quotations/serializers.py`, `backend/jobs/serializers.py`, `backend/accounts/serializers.py`, and `backend/outsourcing/serializers.py`. Decimal API values are serialized as strings in several financial and measurement outputs.
- Expo already uses strict TypeScript and has separate contracts; Phase 5 will not rewrite Expo screens or enable offline measurement replay.

## Planned files

- Modify `frontend/src/types/contracts.ts`: shared identities, measurement, quotation, workforce, project, finance, API error, pagination, and offline queue contracts supported by inspected backend fields.
- Create `frontend/src/types/apiValidation.ts`: narrow runtime guards/parsers for decimal strings, enum values, partial nullable records, pagination, and normalized API errors.
- Create `frontend/src/types/apiValidation.test.ts`: focused tests for accepted and rejected payload shapes.
- Create `frontend/src/types/calculationSafety.ts`: input guards and exact decimal-string helpers at typed calculation boundaries, without replacing server totals or existing quotation formulas.
- Create `frontend/src/types/calculationSafety.test.ts`: decimal precision, malformed/negative values, deductions, quotation input and serialization boundary tests.
- Add focused JSDoc typedefs to `quotationPricing.js`, `measurementRecords.js`, `invoiceSavePayload.js`, and `offlineOperationQueue.js` only where the checker can verify existing behavior without structural rewrites.
- Modify `frontend/tsconfig.contracts.json`: include the shared contracts, validators, tests, and selected JS modules with `allowJs`/`checkJs` for the annotated boundary set.
- Modify `frontend/package.json`: add repeatable `typecheck` and focused `test:contracts` commands while retaining existing scripts.
- Create `frontend/src/types/README.md`: describe field evidence, decimal handling, checker scope, and intentionally untyped legacy areas.
- Update this plan with results and remaining risks; add a Phase 5 completion report after verification.

## Execution tasks

### Task 1: Add focused contract tests first

- [x] Add runtime parser tests for decimal-string validation, optional/null fields, known enum values, pagination, and API errors.
- [x] Add calculation-boundary tests for decimal validation, deductions, exact currency string handling, and current serialized record shapes.
- [x] Run the new tests before implementation and record a failing missing-module result before adding the parser/formatter.

### Task 2: Build shared contracts from existing backend evidence

- [x] Add fields based on inspected Django models/serializers and established web/mobile payloads.
- [x] Use unions for roles, quotation/approval states, payment sources and offline operation states.
- [x] Keep monetary and server-calculated decimal values as strings at network boundaries; keep Django totals authoritative.
- [x] Compile shared types under strict mode.

### Task 3: Add runtime API boundary validation

- [x] Implement composable guards for selected untrusted values; interfaces remain distinct from runtime validation.
- [x] Add a discriminated API error shape without changing Axios refresh or retry semantics.
- [x] Test success record guards, validation, authentication, permission, network, conflict and pagination cases.

### Task 4: Type existing measurement, quotation, and finance utilities

- [x] Annotate `quotationPricing.js` and verify existing formula fixtures unchanged.
- [x] Annotate measurement path/record inputs; validate deductions against server gross without computing area totals.
- [x] Type invoice payment-safe payload selection and preserve the separate payment ledger endpoint behavior.
- [x] Add exact decimal-string validation/comparison and whole-rupee display formatting without duplicating persisted Django totals.

### Task 5: Type workforce, project, and offline states

- [x] Define workforce, attendance approval, ledger entry, project and subcontract status/source types from inspected models.
- [x] Add typed web/mobile queue shapes for local/server IDs, dependencies, base versions, retry state, and actor scope.
- [x] Keep historical subcontract references nullable/omitted; no links were inferred or written.
- [x] Compare current Expo role/offline state unions and Django quotation/attendance statuses; no mobile code change was needed.

### Task 6: Wire the scoped checker and run Phase 5 verification

- [x] Enable strict checking for new `.ts` contracts and selected JSDoc-annotated boundaries; legacy JSX stays out of the checker.
- [x] Run focused TS tests, existing utility tests, typecheck, Vite production build and `git diff --check`.
- [x] Mobile source was not changed, so its typecheck was not rerun.
- [x] No Phase 6 full regression, migrations, live data writes, push or deploy occurred as part of Phase 5.
- [x] Record module coverage and remaining untyped areas in `docs/phase5-typescript-calculation-safety-report-2026-10-17.md` and `frontend/src/types/README.md`.

