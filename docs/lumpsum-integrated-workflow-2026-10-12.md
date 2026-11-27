# Integrated lump-sum quotation workflow — 12 October 2026

Implemented the approved Steps 1–3 inside the existing shared quotation builder. This change is scoped to lump-sum items; measured/grouped quotations retain their pricing workspace and existing item form. Step 1's customer/property/quotation-information markup was compared with its checkpoint and is unchanged.

## Frontend files changed

| File | Correction |
| --- | --- |
| `frontend/src/pages/QuotationBuilder.jsx` | Wire the same cards and item popup into lump-sum Steps 2/3; Add Item/Save Item validation; retain unfinished input; confirm deletion; preserve source fields and existing final actions. |
| `frontend/src/components/QuotationWorkItemSummary.jsx` | Shared compact cards on desktop/mobile, continuously updated subtotal, full View Details with Edit/Delete, and Step 3 line-discount controls using the existing calculator. |
| `frontend/src/components/quotation-work-item-summary.css` | Scoped card/detail/form styling, responsive grid, 64px discount selector and distinct Delete action. |
| `frontend/src/components/QuotationLineItemPopup.jsx` | Extend the existing accessible native popup with optional form title/footer. Its existing default behaviour remains available to measured items. |
| `frontend/src/utils/quotationUnits.js` | Use all existing master MOU IDs; offer common MOUs through the supported `custom_unit` field when no matching master exists; retain saved selections. |

**Backend application files changed: none.** No database migrations or API contracts changed. Existing backend modifications already present in the workspace were left untouched.

QA artifact: `backend/qa/lumpsum_integrated_smoke.py`. Screenshots/logs: `docs/previews/lumpsum-integrated/` and `docs/previews/lumpsum-integrated-{build,lint,smoke}.log`.

Checkpoint: `refs/checkpoints/lumpsum-integrated-2026-10-12` (`4fd3d2d3b592167d9cb92aced7f90cb2c57e774c`). Work remains on `main`; no deployment, push or normal-index staging.

## Components and behaviour

- Reused the shared quotation builder, native `QuotationLineItemPopup`, existing searchable service/product/description/brand controls, room selector and Add Room operation.
- Step 2 has Add Item at the top, multiple compact cards showing product/service, room, brand, quantity/MOU, rate and amount, and subtotal. Discount/GST/terms inputs remain exclusively in Step 3.
- New items remain unfinished until Save Item validates and commits them locally. Closing retains their input; Add Item reopens the unfinished entry. Pending entries are excluded from totals and blocked from Continue, Preview or Draft persistence until completed or deleted. The internal pending flag is stripped from API payloads.
- Cards open the same View Details component in Steps 2 and 3 at every screen size. Edit opens the same item form with parent quotation values; Delete requires confirmation. Editing updates that original item and the existing calculated totals.
- Step 3 includes source summary, clickable cards, existing line/overall discount modes, No GST/Extra/Included GST, percentage, editable terms and the existing financial/read-only review sections.
- Existing Draft authorization and route guards remain in place. Card editing, deletion and adding are disabled when the loaded quotation is locked. Save Draft, Preview/PDF, confirmed Save & Send and saved-ID submission retry logic are preserved.
- The optional coats control follows the current applicability/default rules; backend coats remain valid positive values. MANUAL item amount does not acquire an extra coats multiplier.

## APIs and module links

- CRM/customer: existing `/api/quotations/customers/` relationship-filtered selection.
- Property: existing `/api/quotations/properties/` and selected customer's property filtering.
- Room/area: existing `/api/quotations/properties/{id}/rooms/` GET/POST, room IDs and quotation-room relationships.
- Masters: existing service categories/types, paint types, descriptions, brands and units APIs. Common Nos, Items, Lts, Dozens, Sq ft, Litres, Kg, Packet and Box options use their master ID where present, otherwise existing custom-unit persistence. No master rows are silently created.
- Create/detail/edit: existing `/api/quotations/create/`, `/api/quotations/{id}/`, and atomic PATCH `/api/quotations/{id}/draft/` with the saved timestamp/identifiers.
- Pricing/GST: existing frontend `quotationTotals` and authoritative backend quotation item/Decimal calculation rules.
- Terms: existing `Quotation.terms_conditions`, quotation serializers/metadata and PDF templates. No new field was required.
- Preview/PDF, submit, sharing and customer approval: existing quotation actions/routes retained; no replacement endpoints or workflows introduced.

## Calculation compatibility and persistence

The inspected backend `LUMPSUM` item method forces quantity 1 and uses the rate as the fixed amount. `MANUAL` calculates quantity × rate; `AREA` follows existing measurement rules. This distinction was reported before implementation.

New lump-sum quotation items therefore retain the existing `MANUAL` method inside `MANUAL_LUMPSUM` quotations. Existing fixed `LUMPSUM` lines keep their method and read-only quantity and are labelled as saved fixed amounts. No historical record or calculation enum/meaning was changed.

The essential integration flow saved two items and an explicitly added property room. Master unit/brand IDs, custom Box MOU, descriptions, quantities, rates, coats, room links and terms persisted. Reopening Edit Draft restored those values; a rate edit saved atomically into the same Draft with stable line IDs and matching backend totals. Only one quotation existed throughout.

## Essential verification performed

- Production frontend build passed: imports/routes compiled.
- Focused lint and whitespace checks passed.
- **One isolated happy-path integration scenario passed, 0 failures** (final run 33.884s). It checked required-field feedback, two items, Add Room, master/custom MOU, local subtotal, percentage discount/GST, explicit Draft creation, reopening and atomic Draft update. No browser runtime or API failures were recorded.
- Backend totals matched the existing frontend summary: initial subtotal ₹1,100, overall discount 10%, GST Extra 18%, total ₹1,168.20; rate edit produced total ₹1,062.00.
- **16 screenshots** captured at 360, 390, 430 and 1440px during that single smoke flow. Representative form/cards/details/review images were inspected. No document or popup horizontal overflow occurred.
- Test writes were confined to a temporary SQLite database/media; no saved production customers or quotations were modified.

## Deferred testing and remaining items

As requested, no full frontend/backend regression or extensive end-to-end suite was run. Final testing still needs discount/GST combinations, failed-save/stale-edit/rollback cases, all legacy/mixed quotation round trips, roles/locked statuses, PDF output, Send/retry/sharing/customer acceptance, browser/device coverage and physical keyboards. Earlier browser scripts using the previous table or Add services/Update line labels need locator updates for the approved card UI.

No new backend compatibility blocker was found. The quantity × rate/fixed-lump-sum distinction is handled through existing supported methods. The pre-existing floating quick-action + can overlap a mobile card edge; its global placement was left untouched under the restriction against changing unrelated navigation/global styles. Full testing remains deferred rather than claimed complete.

## Visual evidence

- [Add Item, desktop](previews/lumpsum-integrated/item-form-1440.png)
- [Add Item, 390px](previews/lumpsum-integrated/item-form-390.png)
- [Compact cards, 360px](previews/lumpsum-integrated/services-360.png)
- [View Details, 390px](previews/lumpsum-integrated/view-item-390.png)
- [Review & Finalize, desktop](previews/lumpsum-integrated/review-1440.png)
