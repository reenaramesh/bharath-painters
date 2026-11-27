# Unsaved quotation refresh recovery — 11 October 2026

Create Quotation and Edit Draft now retain unsaved builder inputs in the current browser tab using sessionStorage. Refresh restores the same stage and values before profile defaults are applied. This is browser recovery, not an automatic server Save Draft or Send.

| Feature | Previous issue | Correction | Verification |
|---|---|---|---|
| Refresh during Create | Form reset to Stage 1; unsaved inputs lost | Restore form, manual items, groups, selected rooms/surfaces, measurement version, special walls, pricing, discounts, GST and current stage | Native Chromium Create refresh twice; no quotation writes or new records |
| Refresh during Edit | Only server-saved values survived | Restore local edits against the saved Draft timestamp and preserve stable item/assignment identifiers | Fixed discount survives refresh and failed save; explicit atomic save and reopening retain it |
| Unfinished grouping dialog | Local Paint Areas inputs disappeared | Recover dialog stage, selections, product/specification fields and rate; general-service and special-wall editors use compatible optional recovery props | Open Paint Areas dialog refreshed before Save Paint Areas; name, description, product, rate restored |
| Loading recovered pricing | Recovered Stage 3 could render special-wall scope before rooms loaded | Wait for source measurements before deriving grouped scope/pricing | Real Edit refresh and builder remount regressions passed |
| Save failure | No recovery outside the current render | Keep recovery until explicit persistence succeeds | Injected save rejection, refresh, retry and reopen passed |
| Successful save | Unsaved copy could later be reapplied | Clear that recovery key after confirmed save, including save-success/send-failure handoff | Saved Edit key absent; reopened server values correct |
| Discard | No way to intentionally reset recovery | Confirmed Discard unsaved inputs reloads fresh Create or saved Draft | Cancel preserves inputs; confirm restores saved Draft without changing its record |
| Account/stale isolation | No recovery policy | Scope by account, route and source query; reject recovery when server timestamp changes | Utility isolation test and actual newer-server-Draft browser test passed |
| Storage unavailable | Recovery could otherwise interrupt editing | Warn to Save Draft; keep editor functional when storage access throws | Actual builder integration test with blocked sessionStorage getter passed |

## Application files changed in this task

- `frontend/src/pages/QuotationBuilder.jsx`: recovery initialization/persistence, source restoration guards, lifecycle flushing, explicit-save cleanup, recovery feedback and confirmed discard.
- `frontend/src/utils/quotationRecovery.js`: versioned, account/route-scoped tab storage and stale/corrupt-data handling.
- `frontend/src/components/GroupedQuotationWorkspace.jsx`: optional recovery for unfinished Paint Areas, grouped special-wall and general-service dialogs; reference-data loading guard.
- `frontend/src/components/SpecialWallSheet.jsx`: optional local-form recovery for the existing legacy special-wall sheet.

## Tests and evidence changed

- `frontend/src/utils/quotationRecovery.test.mjs`: new storage/isolation/failure tests.
- `frontend/src/utils/groupedQuotationDraft.integration.test.mjs`: browser storage/event facade, real builder remount and disabled-storage regression tests.
- `backend/qa/quotation_recovery_verification.py`: new native Playwright workflow against an isolated synthetic Django test database.
- `backend/qa/quotation_unified_verification.py`: update the previous refresh assertion to expect unsaved input and stage recovery.
- `backend/qa/quotation_phase4_verification.py`: update the previous Create refresh assertion to expect retained validity and stage.
- This report and `docs/previews/quotation-recovery/` screenshots/result JSON.

## Executed checks

| Check | Final result |
|---|---|
| Focused frontend tests: recovery, unified quotation, pricing, grouped Draft utilities/workspace/builder integrations, Draft saving/permissions, discount controls, submission, document UI | **43 passed, 0 failed** |
| Backend: `quotations.test_draft_repair`, `quotations.test_builder_compatibility`, `quotations.test_paint_areas_master` using normal test migrations | **20 passed, 0 failed**, 19.467s test execution |
| `qa/quotation_recovery_verification.py` | **1 passed**, 42.673s; Create/Edit recovery, failed save, stale recovery, discard, explicit save/reopen; no page/routing errors in final result |
| Scoped Oxlint | Passed |
| Vite production build | Passed; 2,139 modules, 16.62s |
| Python compile and scoped Git whitespace check | Passed; existing Windows line-ending notice only |

The frontend harness initially lacked browser storage/event APIs; its facade was updated without altering production behavior. Early browser runs exposed a source-loading crash that was corrected, and a test attempted line discounts while overall mode was active; the scenario now selects line mode explicitly. A later run completed workflow assertions but failed on intermittent localhost connections for background notifications. The final test uses the direct IPv4 test-server address and passes with an empty errors array. React test-renderer deprecation and Vite plugin timing notices remain informational.

## Visual evidence

Fifteen screenshots cover 360, 390, 430, 768 and 1440px for the recovered open dialog, recovered Create pricing, and Edit pricing after a failed save. Each capture asserts no document horizontal overflow. Representative screenshots were inspected.

- [Recovered unfinished Paint Areas at 360px](previews/quotation-recovery/recovered-open-paint-area-360.png)
- [Recovered Create pricing at 390px](previews/quotation-recovery/recovered-create-pricing-390.png)
- [Recovered Edit pricing at 1440px](previews/quotation-recovery/recovered-edit-after-failed-save-1440.png)
- [Browser results](previews/quotation-recovery/browser-results.json)

## Compatibility and limits

No production backend changes, migrations, pricing-engine changes, historical-record edits, staging, push or deployment. Server Save Draft, atomic version checking, Send confirmation and permissions remain unchanged. Create recovery makes zero quotation API writes until an explicit action.

Recovery is limited to the same browser tab/session. Closing the tab or clearing browser storage can remove it; Save Draft is required for permanent storage and access from another device. Storage-disabled/quota failures show a warning. If the server Draft has a newer timestamp, stale browser data is not applied. Customer/property creation forms remain separate workflows.

Physical devices, cross-device recovery, full unrelated suites, regenerated PDF output, and separate browser scenarios for the legacy special-wall/general-service sheets were not verified in this task. The older unified/Phase 4 browser assertions were updated and compiled, but their full scripts were not rerun here; the new targeted browser test exercises both Create and Edit.

Builder checkpoint before changes: `refs/checkpoints/quotation-recovery-2026-10-11`, `2c47a8d82a65380aaddf691bdb2e1fdee05f67bf`.
