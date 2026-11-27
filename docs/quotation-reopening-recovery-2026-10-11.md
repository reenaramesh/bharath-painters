# Quotation reopening recovery — 11 October 2026

The user clarified that unsaved content disappeared when reopening the quotation page, rather than refreshing its original tab. The previous implementation used sessionStorage and an exact page URL, so a new tab or a different Create entry URL could miss that copy.

Recovery now uses account-scoped localStorage on this browser/device. Reopening the plain New Quotation page resumes the latest unfinished Create from the same creation workflow, including one originally opened from a measurement link. Each saved Draft has its own recovery key. Edit presentation queries do not change that identity. Explicitly opening a different customer/property source does not import an unrelated Create copy. Manual Create retains its own entry route.

Save Draft and Send remain explicit server actions. Opening, refreshing or reopening an editor does not create, save or send a quotation.

## Exact changes

| File | Change |
|---|---|
| `frontend/src/utils/quotationRecovery.js` | Stable account/quotation keys, normalized Create aliases/source queries, latest unfinished Create pointer, persistent reopening lookup, existing same-tab-copy migration, pointer cleanup on save/discard |
| `frontend/src/pages/QuotationBuilder.jsx` | Use persistent browser recovery; retain source lead linkage when reopening without its original query; accurate refresh/reopen feedback |
| `frontend/src/utils/quotationRecovery.test.mjs` | Reopening without source query, different accounts/sources/manual route isolation, Edit query independence, same-tab recovery migration |
| `frontend/src/utils/groupedQuotationDraft.integration.test.mjs` | Exercise persistent storage and unavailable-storage feedback; retain real builder restoration and source-failure checks |
| `backend/qa/quotation_recovery_verification.py` | Close Create tab and open plain New Quotation in a new tab; close/reopen Edit with a changed query; verify persistent cleanup; increase only the temporary test server's accept queue for hydration bursts |
| `docs/previews/quotation-recovery/` | Updated browser results and forty screenshots across eight states |

## Verification

- **46 frontend tests passed**, covering recovery, builder restoration, permissions, discounts/GST, saving, submission retries and document UI.
- **20 backend regression tests passed**: Draft repair, builder compatibility and Paint Areas master suites; normal test migrations, 38.513s test execution.
- **1 expanded native Chromium test passed**, 82.293s, against isolated synthetic Django data. The final result has no page/routing errors.
- Scoped Oxlint, production build (2,139 modules, 11.85s), Python compilation and whitespace checks passed. Existing React test-renderer deprecation and Vite plugin timing notices are informational.

The browser scenario started a measured Create with a customer/property/measurement query, added a paint group and pricing, closed that tab, then opened `/quotations/new` in a new tab. The group, quantity, rate, percentage discount, notes, GST and current stage were restored. The new tab had empty sessionStorage, proving the old tab's session was not required. No quotation was created by recovery.

It also closed Edit and reopened the same Draft with `?view=pricing`; fixed discount 33 and the pricing stage remained. Source-load failures, unfinished dialog recovery, explicit wall deselection, failed save, successful atomic retry/reopen, stale-server-Draft rejection and confirmed discard still passed. The only two quotation writes were an explicitly attempted save rejected by the test and its explicit successful retry.

The first expanded run completed its workflow assertions but recorded a temporary colors-read connection refusal. The isolated Django server had a ten-connection accept queue; this script now uses 128 to accommodate hydration bursts, without suppressing errors or changing production configuration. The final run passed all assertions.

## Screenshots

Forty screenshots cover 360, 390, 430, 768 and 1440px, with a document horizontal-overflow check for every capture. Reopened Create mobile and Edit desktop screenshots were inspected.

- [Reopened Create, original query absent — 390px](previews/quotation-recovery/reopened-create-without-source-query-390.png)
- [Reopened Edit Draft — 1440px](previews/quotation-recovery/reopened-edit-draft-1440.png)
- [Browser verification results](previews/quotation-recovery/browser-results.json)

## Compatibility and limits

No database migrations, production backend changes, historical quotation edits, deployments, staging or push. Existing server permissions, atomic Draft API, timestamp validation, pricing calculations and source relationships remain intact. Recovery clears only the successfully saved/discarded quotation copy; other unfinished source-specific copies are preserved.

Recovery belongs to this account on this browser/device. Clearing browser data, private-session expiry, unavailable storage or another device are outside its persistence guarantee; Save Draft is the permanent server save. Existing matching tab copies can be migrated while still available. Data already lost when an old tab/session was closed cannot be recreated retroactively. Multiple tabs editing the same quotation share the latest local recovery copy; backend stale-edit protection remains active.

Full browser/profile restart, physical devices, cross-device recovery, new PDF generation and the full unrelated application suite were not tested here. The user's original signed-in browser was not directly inspected; native browser verification used isolated accounts. This report supersedes earlier reports' same-tab-only recovery limitation.

Checkpoint before edits: `refs/checkpoints/quotation-reopen-2026-10-11`, `3ff03817025428a48eb11ffd0cdd95f6a8335c1f`.
