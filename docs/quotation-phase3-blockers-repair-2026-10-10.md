# Phase 3 quotation blocker repair

Both blockers are corrected and verified. This report supersedes the failing workflow findings in `quotation-phase-3-verification-phase-4-readiness-2026-10-10.md` for these two actions only.

## Corrected workflow

- Continue changes the local review stage only. Separate keyed controls and `preventDefault` prevent the original React button reuse from submitting the form. The form cannot save from the assignment stage.
- Explicit Save Draft uses the existing atomic endpoint. In-flight guards prevent repeated creation/save calls. Saved identifiers and the latest timestamp are retained for a safe retry if sending fails.
- Save & send requires confirmation, saves the reviewed Draft, and invokes the existing submit endpoint. The existing sharing/customer-login dialog is preserved through a one-time in-memory response handoff; credentials are not written to storage/history. New quotations still save a Draft before the existing detail Send action.
- Refresh/navigation use the existing unsaved-change warning. Accepting refresh restores the last saved Draft; cancelling navigation retains local edits. Continue does not automatically persist local work.
- Add Special Wall opens the existing room/wall/material editor. Quantity comes from the selected saved wall; service, product, coats and rate remain editable. Replacement allocation deducts that area from standard painting.
- An additional process can keep standard painting by unchecking the exclusion option and selecting a distinct existing service. Duplicate wall/service charges are rejected in frontend/backend. Legacy special walls retain replacement behavior. Deleting a replacement restores standard area; deleting an additional process does not.

## Verification

- **66 backend tests passed**, normal migrations enabled against an isolated SQLite test database, including rollback, pricing/discounts, historical snapshots, permissions and two new process regressions.
- **38 frontend tests passed**, including pending-save protection, confirmed Send/retry, one-time submission handoff, permissions, restoration and additional-process duplication tests.
- **One complete Python Playwright workflow passed**, using a temporary Django LiveServer test database. It verifies Continue makes no PATCH, explicit saves, refresh/back warnings, special creation/edit/deletion, distinct primer/texture processes, duplicate rejection, validation failure with retained edits, line/overall fixed/percentage discounts, HTML preview, PDF values, confirmed Send and hidden Edit after Send. Only one quotation was created throughout the test.
- Screenshots at **360, 390, 430, 768 and 1440px**: 41 unique captures, document width equal to viewport width throughout. Changed mobile review and special-wall dialogs were visually inspected. No page-level horizontal overflow found.
- Frontend production build passed. Targeted lint passed before the final submission-handoff addition; final check results are recorded with the task's final verification output. No model migration was required for this repair.

The browser's deliberate 400 validation response produces an expected console/network error. Headless PDF blob navigation reports `ERR_ABORTED`; the actual PDF bytes were received, parsed, rendered and inspected. Real-device keyboards and native PDF viewer controls remain unverified. Existing PDF friendly-group-label differences remain a later document refinement, not a blocker for quantity/rate/discount consistency.

## Exact files changed for this repair

| File | Purpose |
|---|---|
| `frontend/src/components/GroupedQuotationDraftEditor.jsx` | Local Continue, explicit save/send, in-flight guard, latest saved snapshot, feedback |
| `frontend/src/components/GroupedQuotationWorkspace.jsx` | Reachable special-wall action, allocation choice, measured quantity, coats options and process labels |
| `frontend/src/components/grouped-quotation.css` | Scoped allocation-checkbox layout |
| `frontend/src/pages/QuotationBuilder.jsx` | Creation guard and unsaved grouped-work protection |
| `frontend/src/pages/QuotationDetail.jsx` | Consume submission handoff and preserve existing sharing/login dialog |
| `frontend/src/utils/groupedQuotation.js` | Replacement/additional-process allocation and duplicate checks |
| `frontend/src/utils/groupedQuotationDraft.js` | Restore allocation mode |
| `frontend/src/utils/quotationSubmission.js` | One-time expiring memory handoff |
| `frontend/src/utils/quotationBlockers.test.mjs` | Process/quantity/restoration regression tests |
| `frontend/src/utils/quotationSubmission.test.mjs` | Handoff privacy/expiry tests |
| `frontend/src/utils/groupedQuotation.integration.test.mjs` | Update action inventory assertion |
| `frontend/src/utils/groupedQuotationDraft.integration.test.mjs` | Continue/save/send/failure/retry regressions |
| `frontend/src/utils/quotationDraftPermissions.integration.test.mjs` | Sharing/login handoff preservation |
| `backend/quotations/specification_validation.py` | Validate additional services without duplicate wall billing |
| `backend/quotations/test_phase3_blockers.py` | Saved process allocation/deletion and invalid-process rollback |
| `backend/qa/quotation_browser_verification.py` | Isolated real-browser workflow and captures |
| `docs/plans/2026-10-10-quotation-phase3-blockers.md` | Repair plan |
| This report and `docs/previews/quotation-phase3-blockers/` | Delivery evidence |

Checkpoint: `refs/checkpoints/quotation-blockers-2026-10-10` (`eb4df2d3abf24879610f626a93f2d51a45778f3e`). No historical records, customer records, schema migrations, unrelated redesign or deployment operations were performed. Optional `exclude_from_standard` metadata defaults to the legacy replacement rule; new clients must preserve it for additional processes.

## Evidence

[Browser result manifest](previews/quotation-phase3-blockers/browser-results.json), [360px special wall](previews/quotation-phase3-blockers/special-wall-360.png), [390px review](previews/quotation-phase3-blockers/edit-pricing-390.png), [430px assignments](previews/quotation-phase3-blockers/edit-assignments-430.png), [desktop review](previews/quotation-phase3-blockers/edit-pricing-1440.png), [save failure](previews/quotation-phase3-blockers/save-error-360.png), [PDF](previews/quotation-phase3-blockers/verified-draft.pdf).

No remaining blocker was found in the two repaired workflows. The subsequent Contractor Work Order task was explicitly requested after this repair and is tracked separately.
