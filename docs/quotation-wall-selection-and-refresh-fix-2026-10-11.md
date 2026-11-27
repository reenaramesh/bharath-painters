# Wall selection and refresh recovery correction — 11 October 2026

Two issues were reproduced and corrected without changing backend models, APIs or quotation calculations.

| Issue | Root cause | Correction |
|---|---|---|
| Walls checked when opening a new Paint Area | The assignment dialog chose WALL whenever no explicit surface was supplied | New Paint Areas in Create and Edit start with no surface or room selected. The user selects surfaces first. Existing saved selections and explicit room/surface shortcuts remain intact. |
| Refresh can erase recovered Create work when measurements fail to load | The property measurement-records error handler cleared the restored measurement ID; the dependent effect then cleared groups, line items and wall selections, overwriting browser recovery | Preserve the recovered ID and groups on load failure. Retain the already-loaded rooms, surfaces and measurement-version list in tab recovery so recovered pricing and quantities remain visible even when reload APIs fail. Show an error and allow refresh to retry. |

Previously, browser evidence covered successful source reloads. The added regression deliberately rejects source reads after refreshing, covering the failure path that could wipe the recovery copy.

## Exact files changed in this follow-up

Application:

- `frontend/src/components/GroupedQuotationWorkspace.jsx`: remove default WALL selection; explicit empty surface selection; clarify selection order.
- `frontend/src/pages/QuotationBuilder.jsx`: retain recovered source selection on failure; restore/cache loaded measurements and rooms; preserve cached data when no measurement is selected; recovery error feedback.
- `frontend/src/utils/quotationRecovery.js`: validate optional cached-source arrays while accepting earlier recovery entries without those fields.

Tests and evidence:

- `frontend/src/utils/groupedQuotation.integration.test.mjs`: assert a new Paint Area has no checked Walls field; choose Walls explicitly before grouping.
- `frontend/src/utils/groupedQuotationDraft.integration.test.mjs`: reproduce and protect recovered Create groups and measurement version against failed source loading.
- `backend/qa/quotation_recovery_verification.py`: start from plain New Quotation without query parameters, select sources through the UI, check no default surface in Create/Edit, refresh explicit deselection, reject source APIs during both Create/Edit refreshes, then verify normal reload and explicit saving.
- `backend/qa/quotation_unified_verification.py`: use explicit surface selection in the existing creation scenario.
- This report and refreshed evidence under `docs/previews/quotation-recovery/`.

## Executed verification

| Check | Result |
|---|---|
| Regression reproduction before fixes | Both tests failed as expected: Walls checked by default; recovered measurement `901` replaced with an empty ID after loading failed |
| Focused frontend regression suite | **44 passed, 0 failed** |
| Backend Draft repair, builder compatibility and Paint Areas master suites | **20 passed, 0 failed**, 19.950s test execution; normal test migrations |
| Native Chromium refresh verification against isolated synthetic Django records | **1 passed**, 74.319s |
| Scoped Oxlint | Passed |
| Vite production build | Passed; 2,139 modules, 13.84s; informational plugin timing notice |
| Python compilation and scoped whitespace checks | Passed; normal Windows line-ending notice |

The browser test verified all of the following:

- Plain Create → connected customer → property → saved measurement selection.
- No default Walls/Ceiling check in a new Paint Area, including after refresh.
- Saved selections in an existing Edit Paint Area are preserved; deliberately unchecking Walls survives refresh before local Save Paint Areas.
- Unfinished area name, description, product and rate survive refresh.
- Grouped quantity 670, rate 17, percentage discount 12, GST 5, notes and terms remain visible after source endpoints repeatedly return 503 during Create refresh.
- Edit's saved quantity and unsaved fixed discount 33 remain visible during source API failures.
- A subsequent successful refresh retains these values.
- Explicit save failure retains edits; retry saves atomically to the same Draft and clears its recovery copy; reopening shows server values.
- Stale recovery does not override a newer server Draft; confirmed discard affects only unsaved inputs.
- Recovery itself makes no quotation writes. The recorded two Draft writes are the deliberately rejected save and its explicit successful retry.

Early expanded-browser attempts needed a wait for the selected measurement value, rather than assuming network-idle meant the dependent source request had finished, and a Python Playwright argument correction. Those harness issues are fixed; the final run has no page/routing errors or remaining failure. The 503 responses and save rejection are deliberate test inputs.

## Screenshots

Thirty screenshots cover 360, 390, 430, 768 and 1440px across six states. Every capture passed the document-width overflow check; representative mobile captures were inspected.

- [No default surface — 390px](previews/quotation-recovery/new-area-no-default-surface-390.png)
- [Create retained during source failure — 390px](previews/quotation-recovery/create-recovery-source-api-failed-390.png)
- [Edit retained during source failure — 1440px](previews/quotation-recovery/edit-recovery-source-api-failed-1440.png)
- [Final browser results](previews/quotation-recovery/browser-results.json)

## Compatibility and remaining limits

Save Draft and Send remain explicit server actions. Recovery stays in the same browser tab/session; closing the tab or clearing storage can remove it. Already-saved surface selections are restored in Edit rather than being silently removed. Cached source data does not bypass backend permission, scope, quantity or stale-edit validation.

No production data edits, backend production changes, migrations, changes to historical quotations, staging, push or deployment. The original signed-in browser could not be inspected because the installed browser runtime could not initialize; native Playwright verified the local UI with isolated accounts. Physical devices, the entire unrelated application suite and regenerated PDF output were not checked in this follow-up. The full older unified browser script was updated but not rerun; the expanded targeted script covers the affected Create/Edit workflows.

Checkpoint before edits: `refs/checkpoints/quotation-wall-refresh-2026-10-11`, `81e5a91d8cd1f94fce8b1615a42d7dad9e609a69`.
