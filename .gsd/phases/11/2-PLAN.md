---
phase: 11
plan: 2
wave: 1
---

# Plan 11.2: Step 2 — Unified 3-Step Bar & One-Click Jump from Measurements to Quote

## Objective
Make `/properties/:id/measurements` clearly feel like **Step 2 of 3** in the Quotation journey (`1. Customer & Property` ✓ → `2. Measure Rooms` → `3. Calculate Quote`), display the customer & property context clearly, and provide a prominent **`Calculate Quotation →`** button (desktop + sticky mobile bar) that jumps straight into the Quote Calculator (`?step=1`) without bouncing back to Step 0.

## Context
- `.gsd/SPEC.md`
- `.agents/skills/quotation-domain/SKILL.md`
- `frontend/src/utils/measurementRecords.js`
- `frontend/src/utils/measurementRecords.test.mjs`
- `frontend/src/pages/MeasurementCalculator.jsx`

## Tasks

<task type="auto">
  <name>Add quotation-jump and from-quotation URL helpers with unit tests</name>
  <files>
    frontend/src/utils/measurementRecords.js
    frontend/src/utils/measurementRecords.test.mjs
  </files>
  <action>
    - Extend `frontend/src/utils/measurementRecords.js` (keeping existing `continueMeasurementPath` signature and behavior intact!) with:
      - `continueMeasurementPath(propertyId, records, contractorId, preferredId = '', options = {})` — when `options.fromQuotation` is truthy, append `&from=quotation`.
      - `quotationFromMeasurementPath(property, measurementId = '')` — returns `/quotations/new-measured?customer=${property.customer}&property=${property.id}${measurementId ? `&measurement=${measurementId}` : ''}&step=1` (throws or returns `''` safely if `property?.id` or `property?.customer` is missing so links never emit `undefined`).
      - `customerPropertyStepPath(property)` — returns `/quotations/new-measured?customer=${property.customer}&property=${property.id}` so Step 1 in the step bar is clickable back to Customer & Property.
    - Extend `frontend/src/utils/measurementRecords.test.mjs` (keep both existing tests!) with tests for:
      - `fromQuotation: true` appends `&from=quotation` for both resumed and `?new=1` paths.
      - `quotationFromMeasurementPath` includes `customer`, `property`, `measurement`, and `step=1`.
      - `quotationFromMeasurementPath` omits `measurement` when empty, and returns `''` when `property`, `property.id`, or `property.customer` is missing (negative case).
      - `customerPropertyStepPath` produces valid return URL and returns `''` for missing ids.
  </action>
  <verify>cd frontend; node --test src/utils/measurementRecords.test.mjs</verify>
  <done>All URL helpers return deterministic, safe paths with zero `undefined` query segments and pass unit tests covering both normal and missing-ID cases.</done>
</task>

<task type="auto">
  <name>Update MeasurementCalculator step bar, header context, and Calculate Quotation jump actions</name>
  <files>frontend/src/pages/MeasurementCalculator.jsx</files>
  <action>
    - Import `quotationFromMeasurementPath` and `customerPropertyStepPath` from `../utils/measurementRecords.js`.
    - Detect `fromQuotation = searchParams.get("from") === "quotation"`.
    - Update `MeasurementStepBar` to show the unified plain-language 3-step Quotation journey:
      1. **`Customer & Property`** — marked done (emerald check) and rendered as a `<Link>` to `customerPropertyStepPath(property)` when valid so users can jump back in 1 click.
      2. **`Measure Rooms`** — active (`aria-current="step"`, Swiss Orange `#EA580C`).
      3. **`Calculate Quote`** — rendered as a `<Link>` to `quotationFromMeasurementPath(property, measurementId)` when `canQuote` is true (`totals.surfaces > 0 && !waitingForFirstSave && property?.measurement_editing_available !== false`), otherwise shown as the upcoming step.
    - In `AreaList`:
      - When `fromQuotation` is true, make the top back button read **`← Customer & Property`** (navigating to `customerPropertyStepPath(property)` instead of `Properties`).
      - Display `property.customer_name` (if returned by API) next to property name in the header subtitle (no jargon, never render empty bullet separators).
      - Promote **`Calculate Quotation →`** as a high-contrast Swiss Orange primary `<Link>` button when `totals.surfaces > 0` (keeping **`Submit Measurement`** and **`View PDF`** as clear secondary actions beside it). Keep it disabled while `waitingForFirstSave || property?.measurement_editing_available === false` or when `quotationFromMeasurementPath` is empty.
      - When `totals.surfaces > 0` and no room is currently open (`!activeArea`), render a sticky mobile bottom action bar (`md:hidden`, `min-h-12`, Swiss Orange `#EA580C`) with **`Calculate Quotation →`** + total sq.ft summary (do not overlap with `activeArea`'s existing `Done — All Rooms` sticky bar).
      - Preserve all offline sync indicators, `idempotency_key`, server-side math, `submitMeasurement`, `downloadPdf`, room/surface/opening CRUD, and `375px` mobile layout without horizontal overflow.
  </action>
  <verify>cd frontend; node --test src/utils/measurementRecords.test.mjs; npm.cmd run lint; npm.cmd run typecheck; npm.cmd run build</verify>
  <done>Contractors on `/properties/:id/measurements` clearly see `1. Customer & Property ✓ → 2. Measure Rooms → 3. Calculate Quote` and can jump straight to the Quote Calculator (`?step=1`) in one tap from desktop header or mobile sticky footer once measurements exist.</done>
</task>

## Success Criteria
- [ ] `MeasurementCalculator` displays the unified 3-step bar matching `/quotations` and `QuotationBuilder`.
- [ ] Back link returns to `Customer & Property` when opened from the quotation flow (`?from=quotation`).
- [ ] Primary **`Calculate Quotation →`** CTA (desktop + mobile sticky footer) navigates to `/quotations/new-measured?customer=<id>&property=<id>&measurement=<id>&step=1` once surfaces exist.
- [ ] `measurementRecords.test.mjs`, `oxlint`, `typecheck`, and `vite build` pass.
