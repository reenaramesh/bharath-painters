---
phase: 3
plan: 3
wave: 2
depends_on: ["3.1", "3.2"]
---

# Plan 3.3: Swiss Orange Styling, Plain Copy & Room Measurement Tests

## Objective
Align `MeasurementCalculator.jsx` and `quotation-measurement.css` with Swiss Slate + Orange (`#EA580C`) & Obsidian Pro dark mode, replace lingering `"Area Calculation"` jargon, and verify behavior with tests.

## Context
- `frontend/src/pages/MeasurementCalculator.jsx`
- `frontend/src/pages/quotation-measurement.css`
- `frontend/src/utils/measurementEditState.js`

## Tasks

<task type="auto">
  <name>Apply Swiss Orange + Obsidian Pro palette and plain Room Measurements copy</name>
  <files>frontend/src/pages/MeasurementCalculator.jsx, frontend/src/pages/quotation-measurement.css, frontend/src/utils/measurementEditState.js</files>
  <action>
    - Replace hardcoded `#176b9b` teal buttons and `bg-blue-50` accents in `MeasurementCalculator.jsx` and `quotation-measurement.css` with theme tokens (`var(--bp-brand, #EA580C)`, `var(--bp-card)`, `var(--bp-ink)`, `var(--bp-color-surface-muted)`) so both Light (Swiss Slate + Orange) and Dark (Obsidian Pro) themes render cleanly.
    - Replace remaining user-facing `"Area Calculation"` text in `MeasurementCalculator.jsx` and `measurementEditState.js` with `"Room Measurements"`.
  </action>
  <verify>cd frontend; $env:VITE_API_URL="https://bharath-painters-api.onrender.com/api"; npm.cmd run lint; npm.cmd run typecheck</verify>
  <done>Measurement calculator uses Swiss Orange primary actions, readable dark-mode surfaces, and plain-English labels.</done>
</task>

<task type="auto">
  <name>Add measurementEditState unit tests and run full frontend verification suite</name>
  <files>frontend/src/utils/measurementEditState.test.mjs</files>
  <action>
    - Add unit tests verifying draft, submitted, locked, and schema-unavailable `measurementEditState` outputs (including plain-English labels, readOnly flags, and canSubmit rules).
    - Run `oxlint`, `typecheck`, `test:contracts`, all unit/integration tests, and `vite build`.
  </action>
  <verify>cd frontend; $env:VITE_API_URL="https://bharath-painters-api.onrender.com/api"; npm.cmd run lint; npm.cmd run typecheck; npm.cmd run test:contracts; node --test src/utils/measurementEditState.test.mjs src/config/navigation.test.mjs src/utils/hiringNavigation.test.mjs src/components/FloatingQuickActions.test.mjs src/utils/appTheme.test.mjs src/config/routePresentation.test.mjs src/utils/salesHandoffs.integration.test.mjs; npm.cmd run build</verify>
  <done>All tests, lint, typecheck, and production Vite build pass with exit code 0.</done>
</task>

## Success Criteria
- [ ] `measurementEditState.test.mjs` and all frontend contract/unit tests pass.
- [ ] `MeasurementCalculator` uses Swiss Slate + Orange & Obsidian Pro styles with zero legacy `#176b9b` buttons.
