# Phase 5 — Staged TypeScript and Calculation Safety

## Result

Phase 5 establishes a strict, incremental typecheck for shared contracts and selected high-risk utility boundaries. It does not convert the application wholesale or change persisted business calculations. Backend decimal amounts remain decimal strings in the new contracts; invoice display now formats those strings without `Number()` conversion.

| Module | Previous risk | Types/validation added | Files | Tests | Remaining risk |
|---|---|---|---|---|---|
| Identity and customer/property | Repeated stringly typed roles, nullable relationships | Role, verification, permission, customer, property, contact, contractor connection types | `frontend/src/types/contracts.ts` | Typecheck | Legacy pages still consume untyped API objects |
| Measurement | Decimal and nullable fields could be confused; UI could duplicate server calculation | Measurement/version/room/surface/opening/request contracts; decimal parser and exact deduction-vs-server-gross check | `contracts.ts`, `apiValidation.ts`, `calculationSafety.ts`, `measurementRecords.js` | Contract tests + existing measurement path test | Measurement UI and all dimensions are not yet runtime-validated through shared guards; backend totals remain authoritative |
| Quotations | Mixed manual/measurement item shapes and string/number inputs | Distinct quotation type/status, line/draft, discount/GST contracts; selected runtime guards; JSDoc for pricing utility | `contracts.ts`, `apiValidation.ts`, `quotationPricing.js` | Existing quotation pricing tests + typecheck | Legacy preview still converts exact cent totals to JS numbers for display and remains an estimate; formulas unchanged |
| Finance | API decimal strings could lose precision during currency formatting | Payment, receipt, invoice, ledger, advance, and project-finance contracts; exact decimal-string parsing/comparison; exact INR whole-rupee formatter | `contracts.ts`, `calculationSafety.ts`, `financialDisplay.ts`, `Invoices.jsx`, `invoiceSavePayload.js` | 8 contract tests + invoice payload test | Other finance pages are not migrated; draft invoice previews still use existing numeric estimates |
| Workforce | Attendance submitted/approved and ledger entry types could be conflated | Attendance/approval, employee membership, hiring, booking, assignment and source-linked ledger types; display-stage union | `contracts.ts`, `apiValidation.ts` | Contract/typecheck | Wage posting remains blocked by Phase 2 activation gate; no salary policy changed |
| Projects/subcontracting | Historical source linkage could be fabricated or treated as present | Explicit nullable/omitted source-link union, completion and work-order status contracts; guard rejects two simultaneous source links | `contracts.ts`, `apiValidation.ts` | Contract tests | No historical records were changed; legacy serializer views can omit source references |
| API/offline | Untrusted JSON and transport failures lacked a shared typed vocabulary | Runtime guards, pagination parser, normalized error categories, typed web/mobile queue contracts | `apiValidation.ts`, `contracts.ts`, `offlineOperationQueue.js` | Contract tests + existing offline queue tests | Guards are opt-in and not yet wired through every API call; web/Expo maintain separate source contracts |

## Files added or changed for Phase 5

- Added `frontend/src/types/contracts.ts`, `apiValidation.ts`, `calculationSafety.ts`, `financialDisplay.ts` and their focused tests.
- Added `frontend/src/types/README.md` and this report.
- Added `frontend/tsconfig.contracts.json` and `typecheck`, `typecheck:contracts`, and `test:contracts` scripts.
- Added JSDoc types to `frontend/src/utils/quotationPricing.js`, `measurementRecords.js`, `invoiceSavePayload.js`, and `offlineOperationQueue.js`.
- Updated `frontend/src/pages/Invoices.jsx` to format valid API decimal strings exactly while preserving the existing numeric draft fallback.

## Verification

- `npm run typecheck` — passed; strict checking covers shared contracts and the selected JSDoc utility boundaries, not all JSX.
- `npm run test:contracts` — passed, 8 tests.
- Focused existing utility tests (`quotationPricing`, `measurementRecords`, `invoiceSavePayload`, `offlineOperationQueue`) — passed, 12 tests.
- `npm run build` — passed.
- `git diff --check` — passed. Git reported only existing LF/CRLF normalization warnings.
- No backend schema, database migration, or Expo source was changed. Mobile typecheck was therefore not rerun. Full application regression was not run; it remains Phase 6 work.

## Compatibility and remaining work

The inspected role and offline states align with Expo (`CONTRACTOR`, `CUSTOMER`, `PAINTER`, `ADMIN`, `SUPPORT`; `PENDING`, `SYNCED`, `CONFLICT`, `AUTH_REQUIRED`). The inspected quotation and attendance enum values match the Django model values represented in the contracts. Expo still has screen-local broad string types and a separate API error handling shape; there is no shared package or cross-platform runtime validator.

Phase 2 migration activation remains NO-GO per `docs/operations/phase2-activation-readiness-2026-10-17.md`; no migrations were applied. Phase 4 measurement replay remains default-off pending its activation prerequisites. Phase 6 has not started; after this report is reviewed, its comprehensive regression can validate the combined Phase 1–5 work.
