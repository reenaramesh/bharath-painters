# Lumpsum item surface category

Add/Edit Item in Lumpsum Quotation now includes **Surface Category** after Room / Area. The dropdown reuses existing supported surface labels and adds Walls, Ceilings, Texture Walls and Other. It does not require or load a measurement to set the category. General / Not surface-specific preserves support for unrelated services and legacy items without a saved category.

The value is saved in the existing `specification_details.surface` field while retaining other saved specifications. No measured assignment identity or measurement/version reference is introduced. Existing draft payloads preserve the value; the shared review presenter displays it in Review & Finalize. Step 2 desktop tables, mobile cards and item details also show the selected category.

Files: `frontend/src/pages/QuotationBuilder.jsx`, `frontend/src/components/QuotationWorkItemSummary.jsx`, focused test addition in `quotationReviewScope.test.mjs`, and `qa/lumpsum_surface_category_check.py`.

Checks passed: targeted Oxlint; frontend build; three scope/payload tests; browser fixture Add/Edit, item saving, detail display, retained category and unchanged quantity/rate at **360, 390, 490, 768 and 1440px**, with no page horizontal overflow or page JavaScript errors. [390px edit popup](../qa/lumpsum-surface-category/390-edit-item.png).

No backend/schema change was made. Browser fixtures block live writes. Full application regression and generated PDF verification remain deferred.
