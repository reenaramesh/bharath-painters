# Bharath Apps quotation UI and responsive audit

## Scope

UI corrections for the active unified Sqft and Lump-sum quotation module, including its legacy measured/exterior branches and customer-facing quotation screens. Existing routes, three-step workflows, master-data selections, calculations, API contracts, permissions, database models and migrations are preserved. Full application regression and end-to-end persistence testing remain deferred as requested.

## Design system applied

The work uses the existing Bharath `--bp-*` palette, spacing, type, control/card/panel radii, focus styling, shared Button components, existing SectionCard/StatusBadge patterns and Lucide icons. Measured workspace tokens now reference the Bharath system rather than a separate preview palette and font. Quotation-specific CSS is scoped; shared customer/property/PDF changes activate only for the quotation flow.

## Screens and states inspected

| Screen or state | Inspection and correction |
| --- | --- |
| Quotation list | Labeled search/status/date filters; readable mobile cards; desktop table; empty, loading and error states; useful empty-state actions |
| Sqft Steps 1–3 | Customer/property/measurement selection, measured room tables, area assignments, specifications, pricing, discounts/GST, totals, quotation details and terms |
| Lump-sum Steps 1–3 | Customer/property selection, Add Item and compact service cards, read-only final item review, popup pricing/specification editing and final controls |
| Draft edit | Same corrected builder; saved customer/property selections retained |
| Contractor quotation detail | Item table/cards, totals, document section selection, actions and module links |
| Customer quotation list/detail/history | Responsive cards/tables, filters, amounts, item detail and revision request |
| Item Add/View/Edit | Shared quotation popup, scrollable body, accessible close control, readable fields and reachable footer |
| Delete | Existing browser confirmation preserved; cancellation exercised without deleting records |
| Room entry | Existing inline Add Room within the item popup; visible label, placeholder and error styling; no new workflow introduced |
| Add customer/property | Existing creation controls linked from Step 1; quotation-specific native modal layout and shared actions |
| Measured area editor | Selection and specification stages, product/coats/master controls and rate |
| Legacy measured/exterior editors | Saved manual measured items and exterior field selection; native item/area popup and named category/coats controls |
| Legacy special wall | Native modal, area/unit display, master selections and footer |
| Share and invoice-code setup | Existing links/actions retained; native modal styling and shared invoice popup |
| Quotation preview | Native full-screen/mobile dialog, centered desktop document interface, scrollable content, readable descriptions and persistent footer actions |
| PDF preview | Real synthetic PDF rendered; quotation-only dialog semantics, focus handling and wrapping toolbar |

Inactive `ManualQuotationBuilder.jsx` and `QuotationReset.jsx` were identified during source inspection. The active manual and measured routes both use `QuotationBuilder`; those inactive pages were not redesigned. `GroupedQuotationDraftEditor` delegates to the same corrected builder.

## Issues corrected

- Step 3 lump-sum rows exposed inline quantity/unit/rate/discount editing. The review remains read-only; edits and deletion are accessible through item popups.
- Mixed dialog structures and scrolling rules made narrow forms inconsistent. Quotation item, measured-area, exterior, special-wall, customer item, invoice and preview dialogs now use native modal behavior with appropriate scrolling and actions.
- Customer item details referenced an out-of-scope ref. The item view now uses the shared quotation popup.
- Small item metadata, tight card padding, clipped mobile names/descriptions and overlapping delete icon/text were corrected.
- Long work descriptions now use a multiline master-assisted field. Saved description choices and existing handlers remain intact.
- Search placeholders were shortened; visible labels added; quantity/rate/area placeholders and decimal input modes clarified; optional fields and item validation messages made clearer.
- Missing accessible names in list filters, customer/property selection and exterior table controls were corrected.
- Preview quantities no longer round fractional quantities to whole units for display. Calculation functions and API payloads are unchanged.
- Currency display uses Indian grouping and two decimal places, including customer list/history views.
- Status badges no longer squeeze into stacked letters beside long names. The mobile customer summary places quoted value across the full row so INR values remain readable.
- Search controls have consistent height, and secondary popup actions retain the Bharath secondary-button appearance.
- Validity remains in Step 3, as requested earlier. Lump-sum step captions now match Customer & Property, Services & Products, and Review & Finalize.

## Files modified

Quotation pages and scoped styles:

- `frontend/src/pages/Quotations.jsx`
- `frontend/src/pages/QuotationBuilder.jsx`
- `frontend/src/pages/QuotationDetail.jsx`
- `frontend/src/pages/CustomerQuotations.jsx`
- `frontend/src/pages/CustomerQuotation.jsx`
- `frontend/src/pages/CustomerQuotationHistory.jsx`
- `frontend/src/pages/quotation-measurement.css`
- `frontend/src/pages/quotation-ui.css` (new scoped system stylesheet)

Quotation components and their styles:

- `frontend/src/components/QuotationPricingRows.jsx` and `quotation-pricing-rows.css`
- `frontend/src/components/QuotationLineItemPopup.jsx` and `quotation-line-item-popup.css`
- `frontend/src/components/QuotationDiscountControls.jsx`
- `frontend/src/components/quotation-work-item-summary.css`
- `frontend/src/components/GroupedQuotationWorkspace.jsx` and `grouped-quotation.css`
- `frontend/src/components/SpecialWallSheet.jsx` and `special-wall-sheet.css`
- `frontend/src/components/CustomerConnectionFlow.jsx` (quotation branch)
- `frontend/src/components/PropertyForm.jsx` (quotation class variant)
- `frontend/src/components/PdfPreview.jsx` (quotation preview branch)

QA resources:

- `frontend/src/preview/quotationAudit.mjs`: isolated synthetic fixture harness, not imported by application routes
- `qa/quotation_module_audit.py`, `qa/quotation_pdf_audit.py`, `qa/quotation_contact_sheets.py`
- Existing `frontend/src/utils/quotationPricingRows.integration.test.mjs` added earlier in this conversation for the popup-only edit requirement

## Responsive evidence and essential checks

Browser widths: **360, 390, 490, 768, 1024 and 1440px**. Chromium was used with the real React components, actual quotation/customer shell styling and synthetic API-shaped data. Fixture requests block persistence. These are UI checks, not authenticated application end-to-end tests.

Artifacts are in `qa/quotation-module/`:

- `before/`: initial screen captures and findings
- `release-check/`: latest main quotation screen captures; `completed/` retains the preceding comparison pass
- `shell-dialogs/`: customer/property, item, room, deletion cancellation, measured-area, share, invoice-code and revision popups
- `legacy-final/`: legacy measured, exterior and special-wall editors
- `supplement/`: general-service, grouped special-wall, room measurement/contribution, validation and read-only-edit states
- `pdf/`: actual synthetic PDF preview at all six widths
- Each run includes `results.json`; contact sheets provide an overview alongside individual screenshots.

The main shell pass covered 117 states; the dedicated dialog pass covered 96 states; legacy checks covered 27 states; supplemental checks covered 36 states; PDF preview covered six widths. The initial unnamed field findings were fixed. Final run results record page overflow, unnamed controls, render errors and any unsuccessful checks.

Final result: **282 UI checks/captures across the six widths, with no recorded page-overflow, unnamed-field, render-error or unsuccessful-check findings in these runs.** Screenshots and contact sheets were visually reviewed; the final pass corrected additional badge, currency-summary, preview-wrapping and footer-button issues. This count includes fixture-based states and does not represent 282 authenticated end-to-end tests.

`npm.cmd run build` passed. The two focused component checks for popup-only pricing edits and discount mode changes passed. Targeted lint completed with no errors and one existing Fast Refresh export warning in `PdfPreview.jsx`. Repository-wide lint remains blocked by its existing parse diagnostic at `components/ui/BottomSheet.jsx:75`; this task did not modify that file.

Module links were traced against `App.jsx`: list/create, manual/measured entry aliases, detail/edit, customer detail/history, revision history, work scheduling and PDF preview entry points remain connected. No route or API contract changes were needed.

## Gaps and deferred testing

- Full application regression, authenticated creation/reopening/saving/sending, real invoice creation, permissions and backend integration remain deferred.
- Browser fixtures do not include the complete live sidebar/mobile navigation or real device keyboards. Shell styles are included; physical device safe-area and keyboard behavior still need the final device pass.
- Native browser confirmation was checked through dismissal events; browser-owned confirmation chrome is not represented by webpage screenshots.
- Inactive legacy pages were inspected in source only because no active route points to them.
- Live-data extremes, all language/theme variants and real generated customer PDFs remain part of final testing. Synthetic long descriptions, names, fractional quantities and large INR values were included in these UI checks.

No backend files, calculation helpers, API contracts, database models or migrations were changed for this UI audit. Pre-existing workspace changes were retained.
