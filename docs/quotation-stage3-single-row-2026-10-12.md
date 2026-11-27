# Quotation Step 3: one work-item row — 12 October 2026

Replaced the separate service-details panel and pricing controls with one shared Create/Edit line-item table. Each desktop row contains Type of service, Description, Paint type / brand, Coats, Qty, Unit, Rate, Gross, the 64px %/₹ selector immediately beside Discount, Net, and Edit/Delete actions. Saved group names and primer coats remain visible. Mobile/tablet reflow the same row into one labelled card with all fields and actions.

## Files changed for this correction

- `frontend/src/components/QuotationPricingRows.jsx` — single table row per item; existing handlers, saved/custom master labels and calculation utilities retained.
- `frontend/src/components/quotation-pricing-rows.css` — aligned desktop columns, adjacent actions and one mobile card per item; final review styles preserved.
- `backend/qa/lumpsum_work_items_verification.py` — update selectors, exercise inline pricing and discounts, verify saved group names, screenshot the unified table and check the 64px selector/desktop action alignment.
- This report. Application backend code, API contracts and database models were unchanged.

Checkpoint before editing: `refs/checkpoints/quotation-stage3-single-row-2026-10-12` (`579683855e050aad74da90a03711a7b60465bf2c`). Work remains on `main`; no push or deployment.

## Executed checks

- Frontend: 118 existing utility/integration/grouping tests passed, 0 failed.
- Native Python Playwright with isolated Django APIs: both grouped and manual/lump-sum browser scenarios passed (71.727s). A focused grouped rerun also passed (13.218s) after adding distinct saved group-name coverage.
- Create → explicit Save Draft → Edit → changed rate → Save → Reopen preserved identifiers, product, brand, coats, quantities and GST totals. Confirmed/cancelled deletion worked in both scope and pricing stages. Saved deletion stayed local until atomic Draft saving.
- Inline quantity/rate changes and percentage/fixed discounts updated displayed gross/net values without API writes. The existing specifications editor remained reachable from its row button. Measured quantity remained read-only.
- Create and Edit captures at 360, 390, 430, 768 and 1440px: 45 screenshots, document width matched the viewport, no horizontal overflow. Representative Create/Edit captures at every width were inspected. Desktop Edit/Delete share one line; the discount selector is 64px at every checked width.
- Focused frontend lint and whitespace checks passed. Production build completed successfully; its existing plugin-timing notice is advisory.
- Browser scenarios recorded no page errors; the manual scenario recorded no API failures. All writes used temporary test databases/media, without altering saved customer records.

## Evidence and limits

Logs: `docs/previews/quotation-stage3-single-row-{frontend,browser,group-browser,build,lint}.log`. Browser details: `docs/previews/quotation-stage3-single-row/results.json` and `grouped-results.json`.

- [Create desktop table](previews/quotation-stage3-single-row/create-pricing-fields-table-1440.png)
- [Edit desktop table](previews/quotation-stage3-single-row/edit-pricing-fields-table-1440.png)
- [Create 360px card](previews/quotation-stage3-single-row/create-pricing-fields-table-360.png)
- [Edit 390px card](previews/quotation-stage3-single-row/edit-pricing-fields-table-390.png)
- [Edit 430px card](previews/quotation-stage3-single-row/edit-pricing-fields-table-430.png)
- [Create 768px card](previews/quotation-stage3-single-row/create-pricing-fields-table-768.png)

PDF generation and the full backend unit suite were not rerun for this display-only correction. The existing floating quick-action button is visible at the right edge of some mobile captures; its placement was outside this change. No outstanding failure in the executed quotation checks.
