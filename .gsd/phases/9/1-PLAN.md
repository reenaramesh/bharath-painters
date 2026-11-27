---
phase: 9
plan: 1
wave: 1
---

# Plan 9.1: Fixed Sq.ft Unit & All Mobile Popup Alignment

## Objective
Fix **Sq.ft** (`Sq ft`) in the unit place across all quotation entry bars, pricing tables, and line-item popups (removing confusing unit dropdowns), and audit/fix every mobile popup layout and alignment issue (`Edit Item` half-width mobile grid bug, `QuotationPreviewDialog` 3-button mobile footer, `SurfaceDialog` search icon centering, and `GroupedQuotationWorkspace` 3-column mobile squeeze).

## Context
- `frontend/src/utils/quotationUnits.js`
- `frontend/src/components/SingleLineServiceQuickAdd.jsx`
- `frontend/src/components/quotation-line-item-popup.css`
- `frontend/src/components/QuotationWorkItemSummary.jsx`
- `frontend/src/components/quotation-work-item-summary.css`
- `frontend/src/components/QuotationPricingRows.jsx`
- `frontend/src/components/quotation-pricing-rows.css`
- `frontend/src/components/grouped-quotation.css`
- `frontend/src/components/GroupedQuotationWorkspace.jsx`
- `frontend/src/pages/QuotationBuilder.jsx`
- `frontend/src/pages/ManualQuotationBuilder.jsx`
- `frontend/src/pages/MeasurementCalculator.jsx`

## Tasks

<task type="auto">
  <name>Lock Sq.ft as fixed unit across quotation builders and item dialogs</name>
  <files>
    frontend/src/utils/quotationUnits.js
    frontend/src/components/SingleLineServiceQuickAdd.jsx
    frontend/src/pages/QuotationBuilder.jsx
    frontend/src/components/QuotationPricingRows.jsx
    frontend/src/components/GroupedQuotationWorkspace.jsx
    frontend/src/pages/ManualQuotationBuilder.jsx
  </files>
  <action>
    - Add `findSqftUnit(units)` helper in `quotationUnits.js` matching `sq ft`, `sqft`, `sq.ft`, `square feet`, `square foot`, `sft`.
    - In `SingleLineServiceQuickAdd.jsx`: resolve the `Sq ft` unit ID from `masters.units` (fallback `custom_unit: "Sq ft"`), replace the `<select>` unit dropdown with a read-only fixed `Sq.ft` input/pill, and ensure `applySuggestion` keeps `Sq.ft` fixed.
    - In `QuotationBuilder.jsx`: resolve `Sq ft` unit ID automatically when creating manual/additional lines and inside `MobileRateDialog`, replace the editable unit `<select>` with a fixed read-only `Sq.ft` field (`value="Sq.ft"`), syncing `item.unit` (or `custom_unit: "Sq ft"` when no master unit matches).
    - In `QuotationPricingRows.jsx`, `GroupedQuotationWorkspace.jsx` (`AssignmentDialog` and `GeneralServiceDialog`), and `ManualQuotationBuilder.jsx`: render fixed `Sq.ft` instead of unit dropdowns and ensure payload unit IDs always resolve cleanly to the `Sq ft` unit.
    - Keep `batchServiceParser.js` and `serviceHeadingResolver.js` parser unit tests passing without breaking existing contracts.
  </action>
  <verify>
    cd frontend; $env:VITE_API_URL="https://bharath-painters-api.onrender.com/api"; node --test src/utils/groupedQuotationDraft.integration.test.mjs src/utils/batchServiceParser.test.mjs src/utils/serviceHeadingResolver.test.mjs
  </verify>
  <done>
    Every quotation entry form and line-item editor displays `Sq.ft` as fixed and submits valid `unit` / `custom_unit` payloads without unit dropdowns.
  </done>
</task>

<task type="auto">
  <name>Fix all mobile popup alignment, icon centering, and responsive column issues</name>
  <files>
    frontend/src/components/quotation-line-item-popup.css
    frontend/src/components/quotation-work-item-summary.css
    frontend/src/components/quotation-pricing-rows.css
    frontend/src/components/grouped-quotation.css
    frontend/src/pages/QuotationBuilder.jsx
    frontend/src/pages/MeasurementCalculator.jsx
  </files>
  <action>
    - `quotation-line-item-popup.css`: Fix the critical mobile bug on `@media (max-width:639px)` where `.lsq-item-form.is-lumpsum` had a 2-column grid without `.lsq-item-form__full { grid-column:1 / -1; }`. Switch mobile `.lsq-item-form.is-lumpsum` to single-column (`grid-template-columns:minmax(0,1fr)`) and define `.lsq-item-form__full` across all breakpoints.
    - `QuotationBuilder.jsx` (`QuotationPreviewDialog`): Make mobile footer buttons span cleanly (`col-span-2 sm:col-span-1` on primary Save button), unify Swiss Slate + Orange header/button colors, and add safe-area bottom padding.
    - `quotation-pricing-rows.css` & `quotation-work-item-summary.css`: Ensure `.qp-pricing-popup` header uses Swiss Slate + Orange styling, `.qp-editor-fields` aligns Qty + fixed `Sq.ft` + Rate cleanly on mobile, and `.lsq-details` / `.lsq-actions` labels show clearly on mobile viewports without clipping.
    - `grouped-quotation.css`: Under `@media (max-width:639px)`, change `.gq-general-service-fields` to 1-column (or 2-column for Qty+Rate), `.gq-general-service-three-fields` to 2-column with `Product` full-width, `.gq-process-row` to single-column or full-width Select rows, and `.gq-painting-item-dialog .gq-room-list` to 2-column instead of 3-column on narrow screens so labels never squish.
    - `MeasurementCalculator.jsx` (`DialogShell`, `SurfaceDialog`, `DeductionDialog`): Center the `Search` icon inside `Surface Type *` properly (`mt-1.5` on wrapper + `top-1/2 -translate-y-1/2`), add mobile safe-area bottom padding to dialog forms, and verify `DeductionDialog` inputs fit on 360px screens.
  </action>
  <verify>
    cd frontend; $env:VITE_API_URL="https://bharath-painters-api.onrender.com/api"; npm.cmd run lint; npm.cmd run typecheck; npm.cmd run test:contracts; node --test src/utils/groupedQuotationDraft.integration.test.mjs src/utils/quotationRecovery.test.mjs src/utils/quotationPhase3.test.mjs src/utils/groupedQuotation.test.mjs src/utils/salesHandoffs.test.mjs src/utils/propertyDetailLoad.test.mjs src/utils/workflowAttention.test.mjs src/utils/batchServiceParser.test.mjs src/config/navigation.test.mjs; npm.cmd run build
  </verify>
  <done>
    All mobile dialogs/popups across QuotationBuilder, QuotationWorkItemSummary, QuotationPricingRows, GroupedQuotationWorkspace, and MeasurementCalculator render full-width aligned rows on 360px-639px viewports, and lint/typecheck/tests/build pass.
  </done>
</task>

## Success Criteria
- [ ] `Sq.ft` is shown as a fixed unit across Quick-Add, Edit Item, Pricing Rows, Manual Builder, and Measured Assignment popups.
- [ ] On mobile (`< 640px`), `Edit Item`, `Quotation Preview`, `Add Surface`, `Deduct / Add Opening`, `Add/Edit Service`, and `Add Painting Item` popups have zero half-width squished sections, misaligned icons, crushed 3-col dropdowns, or orphaned footer buttons.
- [ ] Full `lint`, `typecheck`, `test:contracts`, `node --test`, and `vite build` pass.
