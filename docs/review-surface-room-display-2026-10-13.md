# Review surface and room display

Review & Finalize now displays the saved **Room / Area** and **Surface Category** alongside the description on desktop, mobile item cards and pricing detail popups. General service entries use the selected room name rather than the service/category name. Grouped painting entries resolve their actual room names from saved contributions.

Existing surface and included-area metadata is reused. Original description text, measured/manual quantities, rates, discounts and totals are unchanged. No backend or schema change was required. General-service surface and room values survive draft restoration.

Files: `frontend/src/utils/groupedQuotation.js`, `quotationServiceDetails.js`, `frontend/src/components/QuotationPricingRows.jsx`, `QuotationLineItemPopup.jsx`, focused `quotationReviewScope.test.mjs`, and isolated audit fixture/script changes.

Verification: nine targeted tests passed; targeted Oxlint passed; frontend build passed. Actual Review & Finalize components were checked with synthetic general-service data at **360, 390, 490, 768 and 1440px**. The description, selected Bedroom 1, Walls surface, mobile details and page overflow checks passed without JavaScript page errors. [Desktop review](../qa/review-surface-room/1440-review.png), [390px details](../qa/review-surface-room/390-details.png).

Browser fixtures block live writes. Full application regression and generated PDF checks remain deferred for this focused review-display change.
