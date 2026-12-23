---
phase: 11
plan: 3
wave: 2
depends_on:
  - 11.1
  - 11.2
---

# Plan 11.3: Step 3 — Simple Auto-Filled Rate Rows Quote Calculator & `?step=1` Auto-Landing

## Objective
When contractors arrive at Step 3 (`Calculate Quote`) — either by clicking **`Calculate Quotation →`** from Measurements (`?step=1`) or **`Continue`** from Step 1 — auto-list every measured room/surface in a simple, easy-to-understand rate table (`Living Room · Walls · 450 sq.ft · Paint/Brand · ₹/sq.ft · Amount`), compute live preview totals while trusting server `net_area`, and keep full compatibility with `groupAssignments`, `GroupedQuotationWorkspace` (via an optional Advanced toggle and for pre-existing grouped drafts), Django pricing/versioning, and existing integration tests.

## Context
- `.gsd/SPEC.md`
- `.agents/skills/quotation-domain/SKILL.md`
- `frontend/src/utils/groupedQuotation.js`
- `frontend/src/pages/QuotationBuilder.jsx`
- `frontend/src/components/GroupedQuotationWorkspace.jsx`
- `frontend/src/utils/groupedQuotationDraft.integration.test.mjs`
- `frontend/src/utils/quotationDraftPermissions.integration.test.mjs`
- `.gsd/phases/11/1-PLAN.md`
- `.gsd/phases/11/2-PLAN.md`

## Tasks

<task type="auto">
  <name>Create pure helper for simple per-room/surface rate rows backed by standard groupAssignments</name>
  <files>
    frontend/src/utils/simpleMeasuredRates.js
    frontend/src/utils/simpleMeasuredRates.test.mjs
  </files>
  <action>
    - Reuse `surfaceOptions`, `surfaceLabel`, `roomContribution` from `./groupedQuotation.js` — NEVER recalculate `length * width * height` or mutate server `net_area`.
    - Implement in `frontend/src/utils/simpleMeasuredRates.js`:
      - `rowIdFor(roomId, surfaceKey)` -> deterministic ID `simple-${roomId ?? 'exterior'}-${surfaceKey}` (so edits/toggles stay stable across renders).
      - `defaultPaintingCategory(masters)` -> returns first painting category id (or first non-general category id, or `""` if none).
      - `isAdvancedGroupedState(state)` -> returns `true` when `state.specials?.length > 0` OR any group in `state.groups` has `room_ids.length > 1` OR `groupSurfaces(group).length > 1` OR id doesn't start with `simple-`.
      - `buildSimpleRateRows(measurement, state, masters)` -> lists every `(room, surfaceKey)` where `roomContribution(...).quantity > 0` (clamping/skipping non-positive areas), merged with any active simple group in `state.groups` and remembered rate/spec (even if temporarily unchecked so re-checking restores the user's entered paint & rate!).
      - `seedSimpleGroupAssignments(measurement, existingState, masters)` -> if `existingState.groups.length || existingState.specials.length || existingState.services?.length`, return `existingState` untouched (never clobber user work or saved drafts!). Otherwise seed one `group` per positive `(room, surfaceKey)` row with `id: rowIdFor(...)`, default painting category, `coats: 2`, `primer_coats: 1`, `work_area` if exterior/interior present, preserving `rates` and `discounts`.
      - `toggleSimpleRowIncluded(state, row, included, measurement, masters)` -> adds/removes the row's group in `state.groups` cleanly while retaining `rates[row.id]` and `savedSpecs[row.id]`? (Keep a tiny non-serialized UI map or preserve `row.spec` via `rates` + React ref/state in the table component so Django payload stays 100% pure `groupAssignments`!)
      - `updateSimpleRowSpec(state, rowId, patch, masters)` -> updates `service_category`, `paint_brand`, `paint_type` (clearing `paint_type` when `service_category` changes if incompatible), `coats`, `primer_coats`, `description`.
      - `updateSimpleRowRate(state, rowId, rawRate)` -> stores valid non-negative decimal string or `""` (rejects negative values so invalid rates cannot sneak in).
      - `applyRateToAllIncludedRows(state, rawRate)` -> sets `rates[group.id]` for every currently included group when `rawRate` is a valid non-negative number string.
    - Write `frontend/src/utils/simpleMeasuredRates.test.mjs` covering:
      - Positive measured room/surface rows auto-generated using exact server `net_area`.
      - Zero/negative measured surfaces skipped (negative/edge case).
      - Seeding never overwrites an existing multi-room or special-wall `groupAssignments` state.
      - `isAdvancedGroupedState` returns `false` for simple 1-room-1-surface groups and `true` for multi-room/multi-surface/special groups.
      - Negative rate rejected (`""` / unchanged), valid decimal rate accepted and applied across included rows.
      - Changing `service_category` clears an incompatible `paint_type`.
      - Toggling a row out removes it from `state.groups` without affecting other rows.
  </action>
  <verify>cd frontend; node --test src/utils/simpleMeasuredRates.test.mjs</verify>
  <done>Pure helper deterministically converts measured server `net_area` rows to/from standard `groupAssignments` with edge-case protection and passing unit tests.</done>
</task>

<task type="auto">
  <name>Build responsive SimpleMeasuredRateTable component and styles</name>
  <files>
    frontend/src/components/SimpleMeasuredRateTable.jsx
    frontend/src/components/simple-measured-rate-table.css
  </files>
  <action>
    - Build `SimpleMeasuredRateTable.jsx` using Swiss Slate (`#0F172A`, `#F8FAFC`) + Orange (`#EA580C`) styling matching `quotation-measurement.css`:
      - Top helper bar:
        - Live summary pills: **`Selected: X sq.ft`** and **`Estimated Subtotal: ₹Y`** (clearly labeled as preview — final GST/totals confirmed on save).
        - Quick shortcut: **`Same rate for all rows (₹/sq.ft)`** numeric input (`inputMode="decimal"`, `min-h-11`) + **`Apply`** button.
        - Secondary link/button: **`Advanced: Group Rooms / Special Walls`** (`onOpenAdvanced`).
      - Desktop table (`hidden md:block`, zero overflow):
        - Columns: Include checkbox, `Room & Surface`, `Area (Sq.ft)` (fixed read-only `net_area`), `Work Type`, `Brand`, `Rate (₹/sq.ft)`, `Amount (₹)`, optional `Details` toggle button (expands `Product`, `Primer Coats`, `Paint Coats`, `Description`).
      - Mobile stacked cards (`grid gap-3 md:hidden`, safe at `375px` width):
        - Each card shows checkbox + `Room & Surface` + read-only `Sq.ft` badge in header, `Work Type` + `Brand` 2-col row, `Rate (₹/sq.ft)` (`16px` font, `inputMode="decimal"`, `min-h-11`) + live `Amount (₹)` side by side, and collapsible `Product & Coats` toggle.
      - Fixed `Sq.ft` unit badge (no unit dropdown, consistent with Phase 9 invariant).
      - Inline validation hint if any included row has an empty/invalid rate or a painting category missing product when product is required by `validateSpec`.
      - When a `Product` with `default_price` is picked and the row's rate is blank, auto-fill the rate from `product.default_price`.
      - Keep `44px` minimum touch targets for all checkboxes, selects, inputs, and buttons.
      - Remember all UI text is for end users (plain language, no internal terms like `groupAssignments`, `MCU`, `MOU`, `net_area`).
  </action>
  <verify>cd frontend; npm.cmd run lint; npm.cmd run typecheck</verify>
  <done>`SimpleMeasuredRateTable` renders clean desktop table and `375px` mobile stacked cards with live subtotal, fixed `Sq.ft` unit, `Apply rate to all` shortcut, collapsible product/coat details, and an Advanced toggle.</done>
</task>

<task type="auto">
  <name>Wire SimpleMeasuredRateTable and ?step=1 auto-landing into QuotationBuilder with integration tests</name>
  <files>
    frontend/src/pages/QuotationBuilder.jsx
    frontend/src/utils/groupedQuotationDraft.integration.test.mjs
    frontend/src/utils/simpleMeasuredQuotation.integration.test.mjs
  </files>
  <action>
    - Update `QuotationBuilder.jsx`:
      - Update step labels for measured flow to `["1. Customer & Property", "2. Measurements", "3. Calculate Quote"]` (keep Direct Price labels clear: `["1. Customer & Type", "2. Work & Price", "3. Total & Send"]`).
      - Add single-fire `autoStepApplied` `useRef` guard: when `!initialQuotation && !recovered && useMeasurements && searchParams.get("step") === "1"` and `dataReady && form.property && selectedMeasurementId && savedRooms.length > 0 && measurements.length > 0`, advance automatically to `step = 1` (do not re-jump when user explicitly clicks `Previous step`!).
      - In `QuotationBuilder.jsx` when entering `step === 1` in `groupedMode && !editing`: if `groupAssignments` is empty (`!groups.length && !specials.length && !services?.length`), auto-seed via `seedSimpleGroupAssignments(assignmentMeasurement, groupAssignments, masters)` (once per `selectedMeasurementId` so manually unchecking every row does not immediately re-seed!).
      - Track `showAdvancedGrouping` boolean state (default `false`; auto-uses `GroupedQuotationWorkspace` when `editing` / `initialQuotation` is present OR `isAdvancedGroupedState(groupAssignments)` is `true` — preserving `groupedQuotationDraft.integration.test.mjs` assertion on `<workspace>` unchanged!).
      - In Step 1 (`step === 1 && groupedMode`), render `SimpleMeasuredRateTable` by default (with **`← Edit Measurements`** link jumping to `/properties/${form.property}/measurements?measurement=${selectedMeasurementId}&from=quotation`), and switch cleanly to `GroupedQuotationWorkspace` when the user clicks **`Advanced: Group Rooms / Special Walls`** (plus a **`← Back to Simple Table`** button when `!isAdvancedGroupedState(groupAssignments)`).
      - Relax Step 1 `canContinue()` only if needed? Check lines 881-885: right now painting categories require `paint_type` or `custom_product_type` in `groupedMode` — ensure `SimpleMeasuredRateTable` surfaces that clearly (or auto-opens the row's `Product & Coats` selector with a friendly inline message `"Choose a paint product for this row"` when blocked) so users are never stuck guessing why Continue failed!
      - Update `frontend/src/utils/groupedQuotationDraft.integration.test.mjs` stubs (lines 34 and 40) to include `SimpleMeasuredRateTable` (and `QuickCustomerPropertyStep` if not already stubbed in Plan 11.1).
    - Create `frontend/src/utils/simpleMeasuredQuotation.integration.test.mjs`:
      - Mount `QuotationBuilder` with `location.search = '?customer=1&property=2&measurement=9&step=1'`, mocked rooms + wall/ceiling measurements + paint masters + `api.post`.
      - Assert it auto-lands on the Simple Rate Rows step (`step === 1`) once measurements finish loading (zero API writes!).
      - Assert `Living Room · Walls` and `Living Room · Ceiling` appear with exact server `net_area`.
      - Enter rates / use `Apply` all-rows shortcut, navigate to `Total & Send` (`Continue`), click `Save draft`, and assert `POST /quotations/` sends the expected items with exact server quantities and non-negative rates — and verify clicking `Previous step` does NOT re-trigger the `?step=1` auto-jump!
    - Run full frontend verification suite.
  </action>
  <verify>cd frontend; node --test src/utils/simpleMeasuredRates.test.mjs src/utils/simpleMeasuredQuotation.integration.test.mjs src/utils/quickCustomerProperty.test.mjs src/utils/measurementRecords.test.mjs src/utils/groupedQuotationDraft.integration.test.mjs src/utils/quotationDraftPermissions.integration.test.mjs; npm.cmd run test:contracts; npm.cmd run lint; npm.cmd run typecheck; npm.cmd run build</verify>
  <done>Clicking `Calculate Quotation →` from Measurements lands straight on `SimpleMeasuredRateTable` with every measured room/surface pre-listed and live ₹ amounts; `groupedQuotationDraft`, `quotationDraftPermissions`, new unit/integration tests, contract tests, `oxlint`, `typecheck`, and `vite build` all pass.</done>
</task>

## Success Criteria
- [ ] Returning from Measurements with `?step=1` lands directly on Step 3 (`SimpleMeasuredRateTable`) without re-entering Customer/Property or re-clicking Step 0.
- [ ] Every measured room/surface row shows read-only server `Sq.ft`, Work/Paint, Brand, `₹/sq.ft` rate, and live calculated amount, with `Apply rate to all` shortcut and `375px` mobile card layout.
- [ ] Existing grouped drafts and `groupedQuotationDraft.integration.test.mjs` continue working via automatic fallback to `GroupedQuotationWorkspace` plus the optional Advanced toggle.
- [ ] Zero backend Django schema or endpoint changes.
- [ ] All targeted tests, `test:contracts`, `oxlint`, `typecheck`, and `vite build` pass.
