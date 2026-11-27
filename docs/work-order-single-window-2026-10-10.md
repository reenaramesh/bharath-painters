# Work Order single-window simplification — 10 October 2026

The Offer Work dialog now contains source selection, vendor assignment, category/item allocation, margin pricing, GST and work details in one scrollable form. The eight-stage progress bar and Back/Continue controls have been removed.

Customer → Property → Quotation filtering, replacement confirmation, unassigned work, separate vendor Drafts and the read-only quotation reference remain. Margin and GST appear together in the existing pricing editor. Work details, dates and terms remain available in a disclosure.

Save Draft is the only creation action. It waits for backend validation of the current selection and pricing; previous preview responses cannot enable saving after an input changes. Atomic saving and retry idempotency use the existing endpoint. Closing retains the unsaved-changes confirmation.

## Files changed for this simplification

| File | Change |
| --- | --- |
| `frontend/src/components/OfferWorkWizard.jsx` | One-window form; dependent selectors; combined margin/GST; current-preview Save guard. |
| `frontend/src/components/offer-work-wizard.css` | Scoped responsive source grid and section spacing. |
| `backend/qa/work_order_offer_wizard_verification.py` | Verify multiple vendors without stage navigation; screenshots and absence of Back/Continue. |
| `backend/qa/work_order_margin_verification.py` | Verify single-window creation followed by existing Draft, PDF, share and acceptance flows. |
| This report | Verification record. |

No backend application files, database schema, pricing calculations, API contracts, historical records or accepted agreements changed for this simplification. Browser mutations use isolated synthetic test data.

## Verification

- Frontend pricing/allocation tests: **8 passed** (`workOrderOfferWizard`, `workOrderMargins`, `workOrderPricing`).
- Scoped Oxlint: passed.
- Vite production build: passed, 2,134 modules.
- Single-vendor native Chromium test: **passed**, 39.418 seconds. Checked mixed percentage/fixed margins, explicit creation, Draft reopen, overall margins, failed-save edit retention, PDF confidentiality, clipboard sharing and recipient acceptance.
- Multiple-vendor native Chromium test: **passed**, 36.741 seconds. Checked two vendors, category/item reassignment, percentage/fixed margins, exclusive/inclusive GST, zero creation requests before Save, one atomic save creating two Drafts, and restored margin/GST on Edit Draft.
- Backend unit suite: not rerun for this frontend-only simplification; browser workflows use the real backend in an isolated test database.

Browser capture widths: **360, 390, 430, 768 and 1440px**. The multi-vendor test checks both document and dialog horizontal overflow. Screenshots were visually inspected at mobile and desktop sizes.

The first multiple-vendor runs failed on a screenshot-test text assertion. The assertion was corrected to match the existing inclusive GST summary: subtotal ₹79.99 contains GST ₹3.81. No tax calculation was changed.

## Evidence

- `docs/previews/work-order-single-window/`: source, allocation, pricing, GST, save and separate Draft screenshots; `results.json`.
- `docs/previews/work-order-margins/`: single-window actions, Draft edits, recipient privacy, generated PDF and `results.json`.

Existing limitation: Open Platform publication still requires its separate Jobs integration. This task changes only preparation layout; issue/share/accept remain explicit actions in the existing Work Order detail workflow.
