---
phase: 5
plan: 2
wave: 2
---

# Plan 5.2: Seamless Measurement-to-Quote Carryover & 1-Tap Paint Assignment

## Objective
When a worker clicks **"Create quotation"** after measuring a property (`/properties/:id/measurements?measurement=X`) or selects a property that has saved measurements, automatically load the saved measurement values, summarize the carried sq.ft clearly at the top, eliminate dead-end measurement screens, and give 1-tap shortcuts in Step 1 (`GroupedQuotationWorkspace`) to assign paints & ₹ rates across measured walls/ceilings without fighting deep multi-step modal screens.

## Context
- `.agents/skills/quotation-domain/SKILL.md`
- `frontend/src/pages/MeasurementCalculator.jsx`
- `frontend/src/pages/QuotationBuilder.jsx`
- `frontend/src/components/GroupedQuotationWorkspace.jsx`
- `frontend/src/utils/groupedQuotation.js`

## Tasks

<task type="auto">
  <name>Auto-select measurement record & display "Measurements Ready" summary banner in Step 0</name>
  <files>frontend/src/pages/MeasurementCalculator.jsx, frontend/src/pages/QuotationBuilder.jsx</files>
  <action>
    - In `MeasurementCalculator.jsx`: clarify the green/orange post-measurement button copy (`Create Quote from Sizes`) on `/quotations/new?customer=...&property=...&measurement=...` and verify when `measurementId` exists it always attaches `&measurement={measurementId}` cleanly.
    - In `QuotationBuilder.jsx`:
      - When `?measurement=` is in URL (and not editing), ensure `useMeasurements` initializes to `true` and auto-selects that measurement ID once loaded.
      - When `useMeasurements === true` and `selectedMeasurementId` has loaded (`sourceReady`), render a crisp **"Measured Areas Loaded"** summary card right below the Saved Room Measurement picker showing:
        - Room count (`assignmentMeasurement.rooms.length`), Net Wall Sq.ft, Ceiling Sq.ft, Other Surfaces Sq.ft, and Total Sq.ft formatted clearly (`en-IN`), with a subtle expandable/inline table (`GroupedQuotationWorkspace phase="measurements"`) so the screen isn't overwhelmed by a huge grid on small phones unless tapped or inspected.
      - When `form.property` has **0 saved measurements** in With-Measurements mode, replace passive text with a clear 2-button recovery box:
        - **`Measure Rooms Now`** (`navigate(continueMeasurementPath(...))`)
        - **`Switch to Quote Without Measurements`** (`changeQuotationType(false)`) — 1 tap switches mode without leaving the page.
  </action>
  <verify>cd frontend; $env:VITE_API_URL="https://bharath-painters-api.onrender.com/api"; node --test src/utils/groupedQuotationDraft.integration.test.mjs src/utils/quotationRecovery.test.mjs</verify>
  <done>Measured sq.ft flows into QuotationBuilder automatically with a clean summary card and 1-tap escape hatch if a property has not been measured yet.</done>
</task>

<task type="auto">
  <name>Add 1-tap Quick Paint shortcuts & simplify labels in GroupedQuotationWorkspace</name>
  <files>frontend/src/components/GroupedQuotationWorkspace.jsx</files>
  <action>
    - Above/alongside `Add Painting Item` in `GroupedQuotationWorkspace.jsx` (`phase === "assignments"`), add plain-English **Quick Start** action buttons when unassigned surfaces exist:
      - **`Paint All Unassigned Walls (X sq.ft)`**: opens `PaintingItemDialog` pre-filled with `surfaces: ["WALL"]`, all available unassigned rooms checked, and starts directly on `stage: 1` (Product + Rate per sq.ft) so a worker can type `"₹18"` + select paint in 1 step!
      - **`Paint Walls + Ceiling (Y sq.ft)`** (when unassigned ceilings also exist): opens `PaintingItemDialog` pre-filled with `surfaces: ["WALL", "CEILING"]` and all available rooms checked, at `stage: 1`.
    - Simplify technical labels in `GroupedQuotationWorkspace.jsx` for workers while keeping domain accuracy and `44px` tap targets (`bp-ui-action` / `min-h-[44px]`):
      - Heading: `"Pick Paint & Price for Measured Rooms"` instead of `"Surface, Materials & Specifications"`.
      - Button labels: `"+ Custom Room Group"`, `"+ Highlight / Texture Wall"`, `"+ Extra Work (Crack fill, Putty, etc.)"`.
      - Field labels in dialogs: `"Rate per sq.ft (₹)"`, `"Unit"` instead of `"Unit / MOU"`, `"Surface Type"` instead of `"General Service Surface Category"`.
      - Empty state hint: *"Tap a Quick Start button above to price all measured walls in 1 step, or pick rooms one by one."*
  </action>
  <verify>cd frontend; $env:VITE_API_URL="https://bharath-painters-api.onrender.com/api"; node --test src/utils/quotationPhase3.test.mjs src/utils/groupedQuotation.test.mjs src/utils/groupedQuotationDraft.integration.test.mjs</verify>
  <done>Workers can assign paint & ₹/sq.ft rate to all measured rooms in 1 tap instead of navigating nested checkboxes and remaining-balance tables.</done>
</task>

## Success Criteria
- [ ] Jumping from `/properties/:id/measurements` lands on Step 0 with all room sq.ft totals summarized cleanly.
- [ ] Unmeasured property offers 1-tap switch between `Measure Rooms Now` and `Without Measurements`.
- [ ] `GroupedQuotationWorkspace` provides 1-tap `Paint All Walls` / `Walls + Ceiling` quick-fill opening straight to Product + Rate.
