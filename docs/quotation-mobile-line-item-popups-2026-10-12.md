# Mobile quotation line-item popups — 12 October 2026

Quotation work items now use compact mobile rows below 768px. Tap a row to open a native popup with full service/product details, specifications, quantities, pricing, discounts and applicable Edit/Delete actions. This applies to both the manual work-item summary in Stage 2 and the shared Create/Edit pricing table in Stage 3.

Popup pricing reuses the existing table row, parent quotation state and calculation utility. There is no second pricing editor or calculation engine. Changes update the collapsed row and remain available after Done, Close or Escape. Outside taps do not dismiss the popup. Save Draft remains explicit; Done only closes the popup. Edit specifications opens the existing editor. Confirmed deletion closes the popup, cancelled deletion keeps it open, and adding a replacement item does not reopen a stale popup.

Desktop retains its existing line-item table; 768px retains its existing labelled card layout. Saved Draft values, measurement quantity protection, discount modes, overall discount/GST summary, final read-only review and atomic saving remain intact. Inactive line discounts have an explanatory message inside the popup.

## Application files changed

| File | Change |
| --- | --- |
| `frontend/src/components/QuotationPricingRows.jsx` | Compact mobile list; same pricing row rendered in the selected popup; existing desktop row retained. |
| `frontend/src/components/QuotationWorkItemSummary.jsx` | Compact mobile scope rows; full details and existing Edit/Delete actions in the popup. |
| `frontend/src/components/QuotationLineItemPopup.jsx` | Shared native popup and compact row display; focus entry/return, Tab wrapping, Escape, and existing body scroll lock. |
| `frontend/src/components/quotation-line-item-popup.css` | Scoped mobile row/popup styling, scrollable content and reachable footer with safe-area spacing. |
| `frontend/src/utils/quotationServiceDetails.js` | Shared existing saved/field/new row-key format. |
| `frontend/src/pages/QuotationBuilder.jsx` | Local deletion handler returns confirmed/cancelled outcome so the popup closes correctly. No saving or pricing change. |

QA: `backend/qa/lumpsum_work_items_verification.py` updated to exercise mobile popups and desktop parity. This report and screenshots are verification artifacts.

Checkpoint: `refs/checkpoints/quotation-mobile-line-popups-2026-10-12` (`9a8d09272eff6861bd3770350e5d0b1dd394cd2f`). Changes remain on `main`; no staging of the normal Git index, push or deployment.

## Executed results

- **118 frontend tests passed, 0 failed.** Existing utility, builder integration and grouping tests.
- **2 native Python Playwright/Django browser scenarios passed, 0 failed** in the final run (61.390s), using isolated temporary SQLite databases and media. The grouped Draft and manual service Create → Save Draft → Edit → change rate → Save → Reopen flows retained saved values and identifiers and verified GST totals.
- Mobile popup percentage/fixed discounts and rate changes recalculated correctly, survived Escape/reopen and updated the compact row. Outside taps retained inputs. Twelve Tab presses and two Shift+Tab presses kept focus inside; closing returned focus to the opener.
- Specifications editing remained reachable from the popup. Confirmed/cancelled saved deletion worked, and unsaved deletion followed by adding another item did not reopen an old popup. Backend saved values were unchanged until explicit atomic Draft saving.
- **49 screenshots captured** at 360, 390, 430, 768 and 1440px, including Create/Edit, grouped pricing and a short 430×640 viewport. Representative images at all sizes were inspected. No document or popup horizontal overflow; the 64px discount selector and reachable Done footer were verified.
- **Production build, focused lint and whitespace checks passed.** No browser page errors or API failures were recorded in the manual workflow; the grouped workflow recorded no page errors.

The initial popup regression failed before implementation as expected. A strengthened keyboard test subsequently exposed native Chromium moving focus to BODY after the final control; explicit Tab/Shift+Tab wrapping corrected it. The final executed suite has no remaining failures.

## Screenshots and logs

- [Create pricing popup, 360px](previews/quotation-mobile-line-popups/create-pricing-fields-popup-360.png)
- [Edit pricing popup, 390px](previews/quotation-mobile-line-popups/edit-pricing-fields-popup-390.png)
- [Edit pricing popup, 430px](previews/quotation-mobile-line-popups/edit-pricing-fields-popup-430.png)
- [Short viewport with scrollable body](previews/quotation-mobile-line-popups/create-pricing-fields-popup-short-430.png)
- [Compact mobile work-item list](previews/quotation-mobile-line-popups/create-summary-360.png)
- [Desktop pricing table](previews/quotation-mobile-line-popups/edit-pricing-fields-table-1440.png)

Logs: `docs/previews/quotation-mobile-line-popups-{frontend,browser,lint,build}.log`; browser checks and screenshot lists are in `docs/previews/quotation-mobile-line-popups/results.json` and `grouped-results.json`.

No backend application code, database models, API contracts or historical records were changed. The full backend unit suite, PDF generation and mobile on-device keyboard behaviour were not rerun for this UI change. Native browser testing verifies the popup in Chromium, including a short viewport, rather than physical devices.
