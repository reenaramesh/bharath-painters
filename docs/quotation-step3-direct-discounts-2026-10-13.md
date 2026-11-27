# Step 3 direct discount editing

The separate Edit pricing action is removed. Line discount type and value are editable directly in the Step 3 table and under mobile item cards for both quotation types. The existing change handler recalculates net amounts and the quotation summary.

For lump-sum quotations, quantity, unit and rate remain display values in the review table; Edit specifications opens the existing item editor. Mobile cards still open the item popup. Line discounts remain disabled in overall-only mode and when editing permission is unavailable.

This supersedes the earlier requirement that every pricing field in the Step 3 lump-sum table be read-only. Calculation formulas and API payloads are unchanged.

Changed: `QuotationPricingRows.jsx`, `QuotationLineItemPopup.jsx`, `quotation-pricing-rows.css`, and the pricing-row regression test. Browser evidence is under `qa/step3-discount/`; the focused script is `qa/step3_discount_check.py`.
