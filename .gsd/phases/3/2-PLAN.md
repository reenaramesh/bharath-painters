---
phase: 3
plan: 2
wave: 1
---

# Plan 3.2: Unified 1-Tap Surface & Opening Deduction Flow

## Objective
Give Desktop and Mobile the exact same fast 1-tap surface buttons (`Wall`, `Ceiling`, `Texture Walls`, `Wood Work`, `Metal`, `Waterproofing`) plus direct 1-click door/window deductions from every surface group.

## Context
- `.agents/skills/quotation-domain/SKILL.md`
- `frontend/src/pages/MeasurementCalculator.jsx`

## Tasks

<task type="auto">
  <name>Unify 1-tap surface quick buttons across mobile and desktop with easy custom search</name>
  <files>frontend/src/pages/MeasurementCalculator.jsx</files>
  <action>
    - Replace the split `SurfaceTab` UI (where desktop hides quick buttons and shows only a search box) with clean 1-tap surface pills (`Wall`, `Ceiling`, `Texture Walls`, `Floor`, `Wood Work`, `Metal`, `Waterproofing`, plus `+ Other surface` searchable picker) on all viewports.
    - Keep `inputMode="decimal"`, `min-h-11` (`>=44px`) touch targets, quantity count, and server-side saving (`saveSurfaceBatch`) intact.
    - Replace confusing abbreviations `L` / `W / H` with clear inline labels (`Length (ft)` and `Height / Width (ft)`) while keeping inputs compact and responsive.
  </action>
  <verify>cd frontend; $env:VITE_API_URL="https://bharath-painters-api.onrender.com/api"; npm.cmd run lint; npm.cmd run typecheck</verify>
  <done>Desktop and mobile both offer instant 1-tap Wall/Ceiling/etc. buttons and clear Length / Width inputs.</done>
</task>

<task type="auto">
  <name>Add direct Deduct Window / Door shortcut inside each room surface card and clear finish bar</name>
  <files>frontend/src/pages/MeasurementCalculator.jsx</files>
  <action>
    - Add a `− Deduct door / window` button right in each saved surface group's header (`group`) inside `SurfaceTab`, pre-targeting that surface group in `DeductionDialog` so contractors don't have to hunt for the separate `Deduct / Add` tab.
    - Add a clear top/bottom room completion action (`Done — All Rooms`) right inside `AreaDetail` on both desktop and mobile.
  </action>
  <verify>cd frontend; $env:VITE_API_URL="https://bharath-painters-api.onrender.com/api"; npm.cmd run build</verify>
  <done>Contractors can add walls and immediately deduct doors/windows without switching tabs or losing context.</done>
</task>

## Success Criteria
- [ ] Same intuitive 1-tap surface pills on desktop and mobile.
- [ ] Every saved surface card has an inline `Deduct door / window` button.
