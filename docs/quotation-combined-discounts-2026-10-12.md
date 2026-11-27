# Combined quotation line and overall discounts ? 12 October 2026

## Completed behaviour

New web quotations default to **Line + Overall** (`BOTH`). Percentage or fixed discounts are editable directly in each work-item pricing row; the existing 64px %/? selector remains beside the input. The overall percentage/fixed discount remains in the final pricing summary. Calculations apply line reductions first, overall reduction against the remaining subtotal second, and existing GST rules last. Discounts cannot reduce a line or the remaining quotation below zero.

Existing `LINE` and `OVERALL` modes retain their previous meaning, and saved/recovered Drafts retain their selected mode. An existing Draft can explicitly choose Line + Overall. Inactive values remain retained when switching modes. Existing sent/accepted records and issued snapshots are not rewritten. Line Net is the amount after the individual line discount; the overall reduction is shown separately below.

The shared frontend/backend pricing utilities, atomic Draft API, PDF generation, existing line-discount summary and Work Order source snapshot were reused. Combined discounts now display in editable pricing, read-only review/preview, saved detail, Customer Portal and PDF. Work Order source allocations apply overall discount proportionally to values remaining after each line discount, preserving exact cents with the existing allocator and keeping source prices private.

A browser-discovered race was also corrected: a late measurement selection response no longer clears independent manually entered work lines. Measured grouping state still resets when its actual source changes. Create/Edit navigation and saves stay explicit.

## Exact application changes for this task

- `backend/quotations/pricing.py`: shared sequential discount breakdown and existing totals output.
- `backend/quotations/discounts.py`: per-line discount/net helpers recognize BOTH.
- `backend/quotations/models.py`: additive BOTH choice; existing server default remains OVERALL.
- `backend/quotations/migrations/0116_quotation_combined_discounts.py`: metadata-only AlterField for choice.
- `backend/quotations/professional_pdf.py`: combined line discounts and separate overall-discount summary, retaining older-mode output.
- `backend/outsourcing/margins.py`: correct combined quotation source eligibility allocation.
- `frontend/src/utils/quotationPricing.js`: cents/half-even sequential totals and breakdown.
- `frontend/src/components/QuotationPricingRows.jsx`: enable inline discounts in BOTH and clarify line Net.
- `frontend/src/components/QuotationDiscountControls.jsx`: Line + Overall option with both financial controls and breakdown.
- `frontend/src/components/QuotationLineDiscountSummary.jsx`: read-only combined breakdown from saved backend amounts.
- `frontend/src/pages/QuotationBuilder.jsx`: new Create default, review/preview breakdown, retained manual lines during late measurement loads.
- `frontend/src/pages/QuotationDetail.jsx`: pass saved quotation context to shared discount summary.
- `frontend/src/pages/CustomerQuotation.jsx`: same saved summary in Customer Portal.

Tests/QA/documentation, kept separate from application staging:
- `backend/quotations/test_combined_discounts.py`
- `frontend/src/utils/quotationPricing.test.mjs`
- `frontend/src/utils/quotationDiscountControls.integration.test.mjs`
- `frontend/src/utils/unifiedQuotation.test.mjs`
- `backend/qa/combined_discounts_verification.py`
- `docs/plans/2026-10-12-combined-quotation-discounts.md`
- This report and `docs/previews/combined-discounts*` evidence.

## Results

| Check | Result |
| --- | --- |
| Focused backend suite, normal migrations on isolated test DB | 50 passed, zero failed (9.069s): combined calculations, API create/reopen/atomic edit, invalid-save preservation, old modes, identity snapshots, Customer Portal access and amounts, Work Order pricing/privacy/source allocation. |
| Frontend suite | 102 passed, zero failed. Focused final restoration/calculation/component checks: 18 passed. |
| Lint and whitespace | Exit 0; existing unrelated lint warnings remain. |
| Final production build | Passed, exit 0 (13.63s). |
| Native Python Playwright workflow | Passed, exit 0 (28.410s): create two work items, percentage/fixed line discounts, overall percentage, explicit Save Draft, reopen Edit, overall fixed discount, rejected save keeps edits and old server total, successful atomic save, downloaded PDF and one quotation only. |
| Responsive Create/Edit screenshots | 360, 390, 430, 768 and 1440px; pricing and overall controls captured in both modes, 20 screenshots; no horizontal overflow or page errors. Mobile pricing/summary and PDF images inspected. |
| PDF consistency | Real downloaded PDF contains both discount breakdowns and final 3,481.00 total. Backend preview PDF regression checks 4,932.40 and no persisted preview record. |
| Migration checks | No additional model drift. sqlmigrate 0116 outputs `(no-op)`; no data migration or destructive SQL. |

Browser test data: initial gross 3,500.00; line discounts 250.00; overall 10% of 3,250.00 = 325.00; GST 526.50; final 3,451.50. After editing: line discounts 450.00, overall fixed 100.00, GST 531.00, final 3,481.00.

Evidence: `docs/previews/combined-discounts-backend.log`, `combined-discounts-frontend.log`, `combined-discounts-build.log`, `combined-discounts-lint.log`, `combined-discounts-browser.log`; `docs/previews/combined-discounts/results.json`, `combined-quotation.pdf`, `combined-quotation-pdf.png` and viewport screenshots in the same folder. Earlier browser attempts exposed the manual-line reset race (fixed) and needed locator corrections for the native unit select and existing prefixed error message; the final stable run passed.

## Compatibility and boundaries

API field names, routes, totals output shape and saved IDs are unchanged. `BOTH` is a new accepted discount_mode value; existing LINE/OVERALL clients and records continue with their original calculations. The updated builder is required to edit the new combined mode correctly. The choice migration is included for release history but was not applied to the application's saved local database. Backend/frontend release coordination is required for new mode support; no release was performed.

All verification used isolated synthetic records/media. No existing customer data or historical quotation was modified. PostgreSQL-specific live behaviour, production accounts and external sharing/delivery were not tested in this task. No automatic deployment, push, commit or feature branch. Work remains on main.

Checkpoint: `refs/checkpoints/combined-quotation-discounts-2026-10-12` (`1abcb2f3407cd99cd339d9e5e25976876ca60814`).
