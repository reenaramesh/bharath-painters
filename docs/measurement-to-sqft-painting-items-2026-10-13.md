# Measurement Calculator to Sqft Quotation update

## Implemented workflow

Existing customer/property selection and measurement versions feed the existing Sqft builder. Step 2 now provides **Surface, Materials & Specifications → Add Painting Item**. One Add/Edit popup selects Painting Area, a saved measured category, one or multiple rooms, material/brand/specifications, painting process and all-inclusive contractor rate. Saved net areas determine quantity; quantity × rate determines amount. No new custom group names or individual wall material-selection controls are introduced.

## Measurement Calculator

- Painting Area is selected independently of the property's default classification. Interior and Exterior surfaces can coexist within one room and measurement version. Existing room/area masters and Add Room stay in use.
- The selected classification filters surface entry and editing. Existing surface classifications are retained when opening an edit; the property default is used only for a new selection.
- Texture Walls uses the existing supported `OTHER` surface with `area_group_name: Texture Walls`. It is available for both classifications. Other supported measurement types remain available, including exterior soffits and parapets.
- Editing a wall to Texture updates that surface record, retaining linked openings. It does not create another wall or subtract texture a second time. Existing legacy special-wall allocations are preserved. Explicit guidance explains how to move an existing wall rather than entering its area twice.
- New category totals and the overall total use saved `net_area`. Existing dimension/deduction calculations and save/version endpoints are retained. Direct-area entry is exposed in the surface editor; existing paintable sides and measurement units remain part of the calculation.

## Sqft Steps 1–3

- **Step 1:** customer/property/version selection stays intact. All measured classifications load for the chosen version. Changing a version when items exist requires explicit confirmation before clearing invalid selections. Stale asynchronous responses cannot replace the current measurement selection.
- **Step 2:** compact item cards expose classification, category, rooms, material, brand, process, quantity, rate and amount. View opens details; Edit reopens the same item identity; Delete confirms and releases its selections. Select All Available skips assigned room/category entries. Editing preserves its own eligible selections.
- **Step 3:** the existing review/pricing/discount/GST/terms/validity controls, draft saving, preview/send and status workflows remain. Saved specification actions reopen the item editor. New item descriptions include classification/category and process, which travel through the existing PDF and customer-portal description contracts.
- Legacy grouped drafts, special-wall allocations, custom units and older nongrouped quotation editors remain compatible. Existing legacy special-wall editing keeps its measured source selection; there is no new wall-by-wall selection entry action.
- Lumpsum runtime changes are outside this update. Its desktop table/mobile-card behavior is retained.

## Assignment identity and payload compatibility

New item metadata records `work_area`, measurement record/version, room identifiers, category, process and authoritative saved-source contributions inside the existing `specification_details` JSON field. Duplicate prevention separates Interior from Exterior, retains own selections on edits, and preserves the conservative behavior of old assignments lacking classification. The backend continues validating source IDs and quantities against the selected property measurement version.

Legacy exterior measurements without a room use a display-only Exterior entry with a **null room identity**, matching the existing backend source contract. No synthetic property-room ID is sent or persisted.

Customer/property CRM, room records, measurement APIs, service/product/brand/unit masters, quotation item serializer, draft endpoint, pricing, PDF labels and portal data contracts are reused. There are no new endpoints, database models, migrations or backend source edits in this update. Classification/category and painting process are carried in existing description/included-area fields for PDF and portal display; structured metadata is retained for draft editing.

## Verification executed

- Frontend build: latest command `npm.cmd --prefix frontend run build`.
- Targeted Oxlint: calculator, builder, item dialog/workspace and assignment utilities, no findings.
- Node tests: 8 assignment/category-total/legacy-draft tests passed; 8 builder integration checks passed, including pricing save/failure retry, double-submit lock, review deletion confirmation and released assignments, measured/manual separation, pagehide/reload recovery and retained inputs after failed measurement reload. The existing production payload-adapter test also passed.
- `qa/painting_payload_check.mjs` and `.py`: actual unchanged Django grouped-source validator accepts mixed Interior/Exterior, Texture and null-room exterior payloads. Actual Decimal pricing returns INR 11,600 for 580 sqft × INR 20. This uses in-memory sources and performs no database writes.
- `qa/painting_item_check.py`: actual components checked at **360, 390, 430, 490, 768 and 1440px**. Add/edit, rate calculation, assigned-selection disabling, own-item editing, delete confirmation, classification separation, calculator totals, builder Steps 2–3 and page overflow passed. No page JavaScript errors were observed.
- Screenshots inspected: mobile popup, pricing footer, desktop cards, calculator totals and builder layouts. The overlapping sticky popup summary was corrected before final capture. Preview fixtures use synthetic data and block live writes.

Representative evidence:

- [390px popup](../qa/painting-items/390-add-popup.png)
- [390px pricing and reachable footer](../qa/painting-items/390-popup-pricing.png)
- [490px calculator totals](../qa/painting-items/490-calculator.png)
- [1440px item cards](../qa/painting-items/1440-items.png)
- [1440px builder Step 2](../qa/painting-items/1440-builder-step2.png)
- [390px builder Step 3](../qa/painting-items/390-builder-step3.png)

## Files changed for this work

- `frontend/src/pages/MeasurementCalculator.jsx`: classification, totals, texture entry guidance, existing surface/direct-area editing.
- `frontend/src/pages/QuotationBuilder.jsx`: all-classification source loading, new exterior creation path, legacy editor compatibility, version confirmation, stale-response protection.
- `frontend/src/components/PaintingItemDialog.jsx`: reusable room/category Add/Edit popup.
- `frontend/src/components/GroupedQuotationWorkspace.jsx` and `grouped-quotation.css`: compact measured item cards, View/Edit/Delete, new popup integration, layout styles.
- `frontend/src/utils/paintingMeasurements.js`: saved category totals and process labels.
- `frontend/src/utils/groupedQuotation.js` and `groupedQuotationDraft.js`: classification-aware selection/duplicates, source quantities and metadata round trip.
- `frontend/src/utils/paintingItems.test.mjs`: mixed-classification, texture, duplicate and version checks.
- Existing `groupedQuotation.integration.test.mjs` and `groupedQuotationDraft.integration.test.mjs`: current component loader/UI expectations and real pagehide recovery event.
- `frontend/src/preview/paintingItemAudit.mjs`, `qa/painting_item_check.py`, `qa/painting_payload_check.mjs`, `qa/painting_payload_check.py`: isolated essential verification.

## Limits and deferred work

No essential schema/backend change is required for this implementation. No migration or data conversion has been applied. Existing texture allocations are not automatically reinterpreted or migrated, and historical versions are not rewritten.

Authenticated end-to-end saves, persisted measurement edits/deductions, generated PDF rendering with new live records, customer acceptance/send flows, permissions across real roles, physical-device keyboard behavior and the full application regression suite remain deferred. In-memory contract checks and browser fixtures do not prove these behaviors. The older comprehensive workspace interaction test still describes the superseded Create Paint Areas workflow and was not included in the final targeted gate; the new popup flow is exercised by the focused browser checks.
