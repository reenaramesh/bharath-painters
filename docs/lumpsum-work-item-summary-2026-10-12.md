# Lump-sum work-item summaries — 12 October 2026

Lump-sum Create and Edit Draft now display each work item's type of service, description, paint type and brand, coats, quantity/unit, price and line total. Desktop uses a table; mobile and tablet use labelled cards with the same fields. Edit opens the existing specification form. Delete requires confirmation and remains local until Save Draft.

The type-of-service column uses the existing Service / Product Category and also shows a saved service name when available. Master identifiers and stored specifications are preserved. Blank entries show individual missing values rather than “New work item”. Separate Service and Colour dropdowns were not added.

Line totals use `quotationTotals`, before discounts and GST. The existing final pricing stage applies discounts and GST. Fixed `LUMPSUM` lines retain their fixed-rate calculation; the existing specification popup now uses the same calculator for its displayed amount.

Saved and unsaved rows have separate React key prefixes in both the summary and pricing views. Browser testing caught a collision between saved ID `1` and unsaved row index `1`; the corrected keys prevent stale rows or prices after deletion/navigation.

## Application files changed

- `frontend/src/pages/QuotationBuilder.jsx` — use the full summary in lump-sum Create/Edit; confirmed local deletion; reuse the calculator in the specification popup.
- `frontend/src/components/QuotationWorkItemSummary.jsx` — new field summaries and Edit/Delete actions, with saved-name fallbacks.
- `frontend/src/components/quotation-work-item-summary.css` — new responsive table/card layout.
- `frontend/src/components/QuotationPricingRows.jsx` — distinguish saved, measured and unsaved row keys.

QA files:

- `frontend/src/utils/groupedQuotationDraft.integration.test.mjs` — update its component stub and check the actual manual item state instead of counting the replaced summary buttons.
- `backend/qa/lumpsum_work_items_verification.py` — isolated native Playwright regression.

Checkpoint: `refs/checkpoints/lumpsum-work-items-2026-10-12`, commit `450e89bc68640657d1e3e5279251cc1854ec34d7`. Work remains on `main`. No backend application code, models, migrations, production records or deployment were changed.

## Executed checks

| Check | Result |
| --- | --- |
| Existing frontend utilities, builder integration and grouping tests | 118 passed, 0 failed |
| `quotations.test_builder_compatibility` and `quotations.test_combined_discounts` | 6 passed, 0 failed |
| Native browser workflow | Passed; no page errors or unexpected API failures |
| Production build | Passed |
| Focused lint | Passed without warnings |

The browser flow created a manual/lump-sum quotation, selected service/product/brand and room, entered two coats, quantity and rate, checked every displayed field, added/deleted an unsaved line, cancelled deletion, explicitly saved the Draft, reopened and edited the rate, and saved again. It also mixed saved/new lines across pricing navigation and deleted a saved line only through an explicit atomic Draft save.

Calculation evidence: 12.5 sq ft × ₹25 = ₹312.50 before GST; the existing 18% exclusive GST yielded ₹368.75. Editing the rate to ₹30 yielded ₹375.00 before GST and ₹442.50 after GST. Saved line IDs, products, brand, coats and quantity were retained on the rate edit. A later explicit replacement save removed the deleted saved line correctly. Only one quotation was created.

Initial checks corrected outdated summary-button expectations, a browser locator for the existing property selector, and test expectations for persisted decimal formatting and the existing GST default. The row-key collision found during the saved-line deletion test was fixed. Final executed checks passed.

## Visual evidence

Matching Create/Edit screenshots were captured at **360, 390, 430, 768 and 1440px**, with no document horizontal overflow. Representative screenshots were inspected.

- [Create, 360px](previews/lumpsum-work-items/create-summary-360.png)
- [Create, 1440px](previews/lumpsum-work-items/create-summary-1440.png)
- [Edit, 390px](previews/lumpsum-work-items/edit-summary-390.png)
- [Edit, 430px](previews/lumpsum-work-items/edit-summary-430.png)
- [Edit, 768px](previews/lumpsum-work-items/edit-summary-768.png)
- [Browser results](previews/lumpsum-work-items/results.json)

Logs: `docs/previews/lumpsum-work-items-frontend.log`, `lumpsum-work-items-backend.log`, `lumpsum-work-items-browser.log`, `lumpsum-work-items-build.log`, `lumpsum-work-items-lint.log`.

Browser writes used an isolated temporary Django test database and media directory. PDF export and physical-device behaviour were not rerun for this display change. Existing calculation/API regression checks were run; no unresolved failure remains in those checks.
