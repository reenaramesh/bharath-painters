# Unified Create / Edit Draft Quotation — 11 October 2026

Create and Edit Draft now use the same `QuotationBuilder`, grouped workspace, pricing rows, financial controls, preview and save orchestration. Separate editor implementations were replaced with compatibility/loading wrappers.

## Audit and correction matrix

| Field / Action | Previous Create | Previous Edit | Difference | Correction |
| --- | --- | --- | --- | --- |
| Navigation | Three stages; manual could skip Stage 2 | Two grouped phases or standalone legacy form | Different progression | Same three stages for every supported mode |
| Customer / Property / Type | Selectable | Saved source without equivalent layout | Different source UI | Same source section; controls read-only after a Draft exists |
| Measurement record / version | Selected record | Loaded record; reconstructed version fallback | Restoration and display risk | Pinned record loaded; actual saved version displayed; unpinned legacy scope says Not recorded |
| Rooms / surfaces / grouping | Grouped workspace | Grouped workspace or room rebuilding controls | Separate editors | Reuse the workspace; preserve existing line/room snapshots and IDs |
| Special walls / separate processes | Grouped assignment controls | Restored grouped assignments | Different navigation | Same workspace and exclusion/duplicate-process rules |
| Service / product / brand / colour | Create controls | Different legacy controls | Missing parity | Shared specifications dialog; saved service/colour and unit references retained |
| Coats / specifications / custom units | Create state and defaults | Separate restore logic | Risk of defaults replacing data | Saved values loaded first; unchanged grouped snapshots preserved |
| Qty / Unit / Rate / Gross / Net | Separate price displays | Grouped or legacy price displays | Different financial editing | One shared row/card; derived and lump-sum quantities remain read-only |
| Line % / fixed discounts | Separate financial list | Separate financial list | Detached from work pricing | 64px %/₹ selector beside discount input inside each row |
| Overall discount / GST | Final controls | Different section placement | Layout mismatch | Same pricing summary; inactive discounts retained without applying twice |
| Validity / prepared by / inspected by / duration | Create fields | Edit fields | Separate UI | Shared fields and state |
| Notes / payment terms / product details / procedures / terms | Create fields | Edit fields | Separate UI | Shared fields; existing blank/false values preserved |
| Product-feature visibility | Create option | Edit option | Different positioning | Shared checkbox with saved value restoration |
| Final review | Preview / totals | No equivalent final section | Missing parity | Separate read-only review with scope, specifications and totals |
| Preview / PDF | Unsaved preview | No equivalent grouped action | Different capabilities | Shared HTML preview and rollback-only PDF preview |
| Save Draft | Create endpoint | Atomic Draft endpoint | Necessary API difference | Shared validation with endpoint-specific adapters |
| Save & Send | Not equivalent | Grouped action | Different final actions | Confirm, save, then submit; customer login/share handoff preserved |
| Failed submission retry | Could remain on Create | Existing Draft identity | Duplicate/reload risk | Saved ID retained; failed Create-and-Send moves to the saved Draft Edit URL |
| Unsaved changes / pending saves | Separate guards | Separate guards | Uneven lifecycle handling | Shared guard; inputs disabled during save; no writes on Continue/Back |
| Legacy ordinary specification JSON | Backend treated any specifications as grouped | Same backend restriction | Valid plain specifications rejected | Group validation applies to grouped claims; ordinary bounded dictionary specifications retained |

## Final workflow and parity checklist

- [x] Stage 1: Customer, property and measurements.
- [x] Stage 2: Surface grouping, materials and specifications; other saved/manual items remain available.
- [x] Stage 3: Editable pricing followed by a distinct read-only final review.
- [x] Same pricing controls and interaction order in Create/Edit, verified from rendered browser DOM.
- [x] Compact 64px discount selector and adjacent input; responsive pricing cards.
- [x] Customer, Property, Quotation Type and Measurement Version read-only in Edit.
- [x] Saved specifications, rates, discounts, room IDs and line IDs preserved across reopen/save.
- [x] Selecting a product does not replace an already-entered rate with its current master default.
- [x] Manual creation does not import measured lines automatically.
- [x] Manual, true line lump-sum, legacy measured and mixed Drafts supported without automatic conversion.
- [x] Explicit Save Draft and confirmed Save & Send; navigation makes no persistence requests.
- [x] Submission retry reuses the saved Draft; Edit URL preserves identity across refresh.
- [x] Existing customer login/share result after submission preserved.
- [x] Issued quotations remain read-only; existing revision actions retained.

## Exact files changed

Application:

- `frontend/src/pages/QuotationBuilder.jsx`
- `frontend/src/pages/QuotationEdit.jsx`
- `frontend/src/components/GroupedQuotationDraftEditor.jsx`
- `frontend/src/components/GroupedQuotationWorkspace.jsx`
- `frontend/src/components/QuotationDiscountControls.jsx`
- `frontend/src/components/QuotationPricingRows.jsx` — new shared financial rows/cards.
- `frontend/src/components/quotation-pricing-rows.css` — scoped responsive styling.
- `frontend/src/utils/unifiedQuotation.js` — hydration, saved-item preservation, atomic payload adapter and save/send identity handling.
- `backend/quotations/specification_validation.py` — ordinary legacy specification compatibility; grouped reference checks retained.

Tests / evidence:

- `frontend/src/utils/unifiedQuotation.test.mjs`
- `frontend/src/utils/groupedQuotationDraft.integration.test.mjs` — migrated to exercise the actual shared builder.
- `frontend/src/utils/quotationDraftPermissions.integration.test.mjs` — permission checks retained; legacy delegation updated.
- `backend/quotations/test_builder_compatibility.py`
- `backend/qa/quotation_browser_verification.py` — existing entry point delegates to unified verification.
- `backend/qa/quotation_unified_verification.py`
- `backend/qa/quotation_variants_verification.py`
- This report and generated files under `docs/previews/quotation-unified/` and `docs/previews/quotation-unified-variants/`.

## Compatibility and safety

No models, database fields, status values, pricing engines or API endpoints were replaced. Create uses `/quotations/create/`; Edit uses `/quotations/:id/draft/` with `expected_updated_at`; submission and preview retain their existing APIs. Existing shared discount controls retain their original default behavior for other callers.

The backend compatibility correction accepts ordinary manual specification dictionaries without requiring a grouped measurement. Invalid types/oversized dictionaries are rejected. Group schema markers, assignment references, measurement ownership/version and duplicate surface/process validation remain enforced.

No destructive migration, deployment or production-data mutation was performed. Browser writes use isolated synthetic Django test databases. Checkpoint: `refs/checkpoints/unified-quotation-2026-10-11`, commit `270b969faa950e6b6490d065d5aed35e40537853`.

## Executed verification

| Check | Result |
| --- | --- |
| Focused frontend pricing, shared builder, restoration, permissions and submission suites | **34 passed** |
| Backend compatibility, atomic Draft repair, Phase 3, blocker, identity snapshot and grouped specification suites | **43 passed**, 55.351 seconds |
| Grouped native Chromium workflow through existing QA entry point | **Passed**, 75.335 seconds |
| Manual / lump-sum / legacy / mixed and submission-retry browser verification | **2 passed**, 73.133 seconds; includes refresh after failed send and unsaved PDF totals |
| Scoped Oxlint | Passed |
| Vite build | **Passed**, 2,137 modules, 16.83 seconds |
| Migration dry run | No changes detected |
| Python compilation | Passed |

Frontend checks include mode exclusivity, percentage/fixed discounts, GST/rounding, snapshots versus changed masters, independent service quantity changes, atomic failure retention, pending-save disabling and repeat-click protection. Backend checks include rollback, stale edits, foreign identifiers, owner/connection permissions and historical commercial identity.

Grouped browser verification covers measurement version 3, multiple rooms/surfaces, distinct products/rates, special-wall replacement, a separate primer process, duplicate-process rejection, percentage/fixed line discounts, overall discounts, failed saves, reopening, unsaved-change warnings, preview, PDF and confirmed submission. Verified totals include ₹13,251.40, ₹13,667.35 and final PDF ₹13,806.00.

Variant browser verification also checks that selecting a product with master rate 999 does not overwrite saved rate 100.01. Lump-sum, legacy and mixed unsaved PDF previews match saved totals and leave quotation counts unchanged. Failed Create-and-Send is tested through redirect to the saved Edit URL, browser refresh and retry: exactly one Create, one subsequent atomic PATCH and one quotation record.

Browser console events from the intentional failed-save injection (400) and cancellation of a blob PDF view are expected test events. The initial unsuccessful runs exposed loading/validation issues and stale harness selectors; these were corrected and rerun. No final frontend/backend regression failure remains.

Final browser runs also pass. The variant harness was corrected to tolerate cancelled old GETs during navigation and capture PDF bytes at API receipt rather than depending on Chrome's retained response-body cache.

## Screenshot comparison

Matched captures are available at **360, 390, 430, 768 and 1440px**. Recorded captures have no document horizontal overflow. Mobile and desktop images were inspected.

| State | Create | Edit |
| --- | --- | --- |
| Grouped pricing, mobile | [360px](previews/quotation-unified/create-pricing-360.png) | [360px](previews/quotation-unified/edit-initial-pricing-360.png) |
| Grouped pricing, desktop | [1440px](previews/quotation-unified/create-pricing-1440.png) | [1440px](previews/quotation-unified/edit-initial-pricing-1440.png) |
| Manual pricing, mobile | [390px](previews/quotation-unified-variants/manual-create-pricing-390.png) | [390px](previews/quotation-unified-variants/manual-edit-pricing-390.png) |
| Manual pricing, desktop | [1440px](previews/quotation-unified-variants/manual-create-pricing-1440.png) | [1440px](previews/quotation-unified-variants/manual-edit-pricing-1440.png) |

The other viewport captures, save error, assignment dialogs, saved detail and rendered PDF are in the same directories. Machine-readable results: `browser-results.json`, `variants-results.json` and `submit-retry-results.json`.

## Remaining discrepancies / verification limits

- Existing PDF captions use rooms/surfaces instead of custom friendly group titles. Scope and financial values were verified; historical PDF templates were not redesigned.
- Create input strings can display `10` while reopened values display backend-normalized `10.00`; numeric values, fields and ordering match.
- Legacy/mixed fixture creation uses the existing API, followed by browser reopen/save/preview checks. Manual and grouped creation are exercised through the UI.
- The full unrelated application test suite and a production dataset scan were not run. No deployment or real customer acceptance was attempted.
