# Step 3 service details — 12 October 2026

Step 3 now displays the same service information as the initial lump-sum work-item summary: type of service, description, paint type, brand and coats. Saved primer coats also appear for grouped work when present.

Each work item shows these details above its existing `Qty | Unit | Rate | Gross | %/₹ | Discount | Net` controls. Desktop pricing headers appear beside the relevant row; mobile uses labelled cards. The compact discount selector remains 64px. Edit specifications is preserved. Lump-sum services also have the confirmed Delete action in Step 3; deletion is persisted only through explicit Save Draft. Measured/grouped scope editing continues through its existing editor.

Both stages use one shared display lookup for master names and saved/custom fallback values. No master IDs, quantities, rates, discounts, specifications, API payloads, calculation rules or historical records were changed by that lookup. Create and Edit Draft use the same pricing component.

## Changed application files

- `frontend/src/components/QuotationPricingRows.jsx` — service detail display, row-specific pricing labels and lump-sum Delete action.
- `frontend/src/components/quotation-pricing-rows.css` — responsive detail block and action layout.
- `frontend/src/pages/QuotationBuilder.jsx` — pass existing master data and the existing local deletion handler.
- `frontend/src/components/QuotationWorkItemSummary.jsx` — reuse the shared display lookup.
- `frontend/src/utils/quotationServiceDetails.js` — new shared display lookup.

QA: `backend/qa/lumpsum_work_items_verification.py` now verifies Step 3 detail display, restored values, confirmed/cancelled deletion, and grouped specifications including primer coats.

Checkpoint: `refs/checkpoints/quotation-stage3-service-details-2026-10-12`, commit `9491e47b3973dfc24150a358577e9e10633bcdfc`. Changes remain on `main`; no deployment or push was performed.

## Executed verification

- 118 frontend utility, builder integration and grouping tests passed; 0 failed.
- Native Playwright lump-sum Create → Save Draft → Edit → changed rate → Save passed. Saved specifications, identifiers and final totals including GST were retained. Deleting a saved line from Step 3 remained local until the explicit atomic Draft save.
- Native Playwright grouped Draft verification passed: service/category, description, product, brand, coats, primer coats, measured quantity protection and existing gross amount were correct.
- 35 screenshots captured at 360, 390, 430, 768 and 1440px; no document horizontal overflow. Representative row captures were visually inspected.
- Frontend production build passed; focused lint passed without warnings.

Logs: `docs/previews/quotation-stage3-fields-frontend.log`, `quotation-stage3-fields-browser.log`, `quotation-stage3-fields-group-browser.log`, `quotation-stage3-fields-build.log`, `quotation-stage3-fields-lint.log`.

Browser writes used isolated temporary Django test databases and media. Backend application code was unchanged; backend unit suites and PDF generation were not rerun for this display-only change. No unresolved failure remains in the executed checks.

## Screenshots

- [Create pricing row, 360px](previews/quotation-stage3-service-fields/create-pricing-fields-row-360.png)
- [Edit pricing row, 390px](previews/quotation-stage3-service-fields/edit-pricing-fields-row-390.png)
- [Edit pricing row, 430px](previews/quotation-stage3-service-fields/edit-pricing-fields-row-430.png)
- [Edit pricing row, 768px](previews/quotation-stage3-service-fields/edit-pricing-fields-row-768.png)
- [Edit pricing row, 1440px](previews/quotation-stage3-service-fields/edit-pricing-fields-row-1440.png)
- [Grouped pricing row, 360px](previews/quotation-stage3-service-fields/grouped-pricing-row-360.png)
