# Retained quotation item validation correction

The reported error was reproduced in an isolated browser test: open Add Item, attempt an incomplete save, close, Continue, reopen and complete all fields, then close. The old global alert remained and the pending flag still excluded the completed item.

Completed retained items now use actual field validation instead of the pending flag alone. They appear in cards, subtotal, review and explicit Draft saving. Incomplete retained items report the specific missing fields. Opening or closing the item editor clears outdated item-validation messages without suppressing unrelated save failures. Inputs remain retained; no automatic backend save was introduced.

Application files changed:

- `frontend/src/pages/QuotationBuilder.jsx`
- `frontend/src/components/QuotationWorkItemSummary.jsx`
- `frontend/src/utils/quotationItemValidation.js` (shared existing field checks)

Verification files:

- `frontend/src/utils/quotationItemValidation.test.mjs`
- `backend/qa/lumpsum_integrated_smoke.py`

Executed results:

- Original reproduction failed as expected before correction.
- Five focused validation tests passed.
- Focused frontend lint and production build passed.
- One isolated browser/API integration test passed (29.763 seconds): incomplete validation, completed popup close, refresh recovery, Continue, two-item totals, explicit Save Draft, reopen Edit, update and atomic Save. No runtime or API failures.
- Screenshots captured at 360, 390, 430 and 1440px; width checks passed. The 390px item-card screenshot was visually inspected.
- No production backend records were changed. Temporary SQLite and media were used. No API, calculation, schema, migration or deployment changes.

Evidence: `docs/previews/lumpsum-retained-validation/`, corresponding build/lint/smoke logs and `lumpsum-retained-validation-red.log`. Broader regression testing was not run for this focused correction. The existing floating quick-action button overlap remains outside this fix.
