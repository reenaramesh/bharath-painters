---
phase: 4
plan: 2
wave: 1
---

# Plan 4.2: Shared Wall Height & Compact Single-Screen Deduction Sheet

## Objective
Stop making painters re-type wall height (`10 ft`) across multiple walls, and compact `DeductionDialog` (`Window / Door / Opening`) so adding a deduction fits on one phone screen without vertical scrolling.

## Context
- `.agents/skills/quotation-domain/SKILL.md`
- `frontend/src/pages/MeasurementCalculator.jsx`
- `frontend/src/utils/measurementEditState.test.mjs`

## Tasks

<task type="auto">
  <name>Auto-carry previous wall height when adding lines plus Apply H1 to all</name>
  <files>frontend/src/pages/MeasurementCalculator.jsx</files>
  <action>
    - When tapping `+ Add another Wall`, auto-copy `breadth` (`Height`) from the previous row when available so painters only enter Length (`L`) and Count.
    - Add an `Apply H1 to all` helper button beside `+ Add another Wall` when 2+ rows exist with a height in Row 1, allowing quick uniform height updates without re-typing.
    - Do NOT add a Quick 4-Wall Room Fill box (explicitly excluded by user).
  </action>
  <verify>cd frontend; $env:VITE_API_URL="https://bharath-painters-api.onrender.com/api"; npm.cmd run lint; npm.cmd run typecheck</verify>
  <done>Adding another wall carries Height automatically without a separate Room Box widget.</done>
</task>

<task type="auto">
  <name>Redesign DeductionDialog into a no-scroll compact mobile layout</name>
  <files>frontend/src/pages/MeasurementCalculator.jsx</files>
  <action>
    - Replace the 6 tall stacked inputs in `DeductionDialog` with a clean mobile-first sheet:
      - Compact `Apply To` chip/pill selector (or clean inline select if multiple surfaces exist) + `Deduct (-)` / `Add (+)` compact pill toggle.
      - 1-tap `Item Type` pills (`Window`, `Door`, `Wardrobe`, `Vent`, `Opening`, `Other`) instead of hunting in a dropdown.
      - Optional quick size chips (`Door 3×7`, `Window 4×4`, `Vent 2×2`) that pre-fill `W × H` in 1 tap (while remaining completely editable).
      - Single horizontal 3-column grid (`W (ft)`, `H (ft)`, `Qty`) on ONE baseline row (`min-h-[44px]`, `inputMode="decimal"`) + compact inline optional `Label` input + live deduction total bar & Save button visible together on a 375px screen without scrolling.
    - Run full frontend `oxlint`, `typecheck`, `test:contracts`, unit tests, and `vite build`.
  </action>
  <verify>cd frontend; $env:VITE_API_URL="https://bharath-painters-api.onrender.com/api"; npm.cmd run lint; npm.cmd run typecheck; npm.cmd run test:contracts; node --test src/utils/measurementEditState.test.mjs src/config/navigation.test.mjs src/utils/hiringNavigation.test.mjs src/components/FloatingQuickActions.test.mjs src/utils/appTheme.test.mjs src/config/routePresentation.test.mjs src/utils/salesHandoffs.integration.test.mjs; npm.cmd run build</verify>
  <done>`DeductionDialog` fits comfortably on a 375px viewport with 1-tap type chips and aligned W · H · Qty inputs; all builds and tests pass.</done>
</task>

## Success Criteria
- [ ] Painters no longer re-type wall height per row; Quick 4-Wall Room Fill is omitted per user feedback.
- [ ] `DeductionDialog` shows type pills and aligned 1-row `W · H · Qty` inputs without vertical clutter.
- [ ] Full lint, typecheck, contract tests, unit tests, and production build exit 0.
