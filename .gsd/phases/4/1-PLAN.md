---
phase: 4
plan: 1
wave: 1
---

# Plan 4.1: Aligned Single-Header Compact Measurement Sheet

## Objective
Fix the mobile staggered input alignment (`Height / Width (ft)` wrapping to 2 lines) and eliminate repeated field labels on every surface line so multiple walls look like a crisp, fast mobile calculator sheet.

## Context
- `.agents/skills/quotation-domain/SKILL.md`
- `frontend/src/pages/MeasurementCalculator.jsx`
- `frontend/src/pages/quotation-measurement.css`

## Tasks

<task type="auto">
  <name>Replace per-card repeated field labels with a single crisp column header and compact aligned rows</name>
  <files>frontend/src/pages/MeasurementCalculator.jsx</files>
  <action>
    - Inside `SurfaceTab` (`selected` editor), render the column labels **once** at the top of the sheet (`L (${unit})`, `H / W (${unit})`, `Qty`) using short single-line labels with `whitespace-nowrap` so boxes never stagger vertically on `375px` phones.
    - Render each line (`row`) as one compact card/row:
      - Compact header strip with editable inline name (or `#1` / `Wall 1` subtle input), live calculated sq.ft pill (`= 300 sq.ft`), and trash button (`min-h-[44px]`).
      - Tight 3-column input row (`grid-cols-[1fr_1fr_0.7fr] gap-2 items-center`) where every `<input>` (`L`, `H / W`, `Qty`) sits on the exact same baseline with `min-h-[44px]`, `inputMode="decimal"`, and no repeated `<label>` wrappers inside every row (use `aria-label` cleanly per input!).
  </action>
  <verify>cd frontend; $env:VITE_API_URL="https://bharath-painters-api.onrender.com/api"; npm.cmd run lint; npm.cmd run typecheck</verify>
  <done>All numeric inputs align on a horizontal baseline at 375px width with zero repeated L/W/Qty labels or label wrapping.</done>
</task>

## Success Criteria
- [ ] Single shared header (`L (ft)`, `H / W (ft)`, `Qty`) instead of repeated labels on every row.
- [ ] All inputs stay horizontally level on mobile (`375px`).
