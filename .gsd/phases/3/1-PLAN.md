---
phase: 3
plan: 1
wave: 1
---

# Plan 3.1: Guided 3-Step Flow & 1-Tap Room Creation

## Objective
Remove the confusing dead-end cold start on `/properties/:id/measurements?new=1` so a contractor can add a room in 1 tap and jump straight into measuring it.

## Context
- `.agents/skills/quotation-domain/SKILL.md`
- `frontend/src/pages/MeasurementCalculator.jsx`
- `frontend/src/utils/offlineOperationQueue.js`

## Tasks

<task type="auto">
  <name>Add guided 3-step measurement banner and clean cold-start room card</name>
  <files>frontend/src/pages/MeasurementCalculator.jsx</files>
  <action>
    - Add a compact 3-step progress banner at the top of `AreaList` (`1. Add rooms -> 2. Measure surfaces & doors -> 3. Submit & create quote`) highlighting the active step cleanly.
    - Hide the redundant `savedTotals` box and empty `All room measurements` table when `totals.surfaces === 0`, replacing the dead-end empty room box with a friendly hero prompt (`Add your first room`) featuring 1-tap quick room buttons (`Living Room`, `Master Bedroom`, `Bedroom`, `Kitchen`, `Bathroom`, `Balcony`, `Exterior Wall`) and a custom `+ Add Room` CTA.
    - Keep `offlineOperationQueue` pending-room alerts and server-side idempotency keys untouched.
  </action>
  <verify>cd frontend; $env:VITE_API_URL="https://bharath-painters-api.onrender.com/api"; npm.cmd run lint; npm.cmd run typecheck</verify>
  <done>New measurement sheets open directly with a clear 1-tap room starter instead of disabled buttons and empty tables.</done>
</task>

<task type="auto">
  <name>Streamline AreaDialog and open clicked rooms directly into measuring</name>
  <files>frontend/src/pages/MeasurementCalculator.jsx</files>
  <action>
    - Update `AreaDialog` so contractors can either click a quick preset room chip (`Living Room`, `Bedroom`, `Kitchen`, `Bathroom`, `Hall`, `Balcony`, `Exterior`) for instant creation, or type a room name + choose `Interior` / `Exterior` / `Other` directly in one step (no hidden disabled input waiting on Section first).
    - Clicking a room card on Desktop or Mobile opens the room editor directly (`editArea(area)`), while keeping `Summary / View` and `Delete` inside `AreaActions`.
  </action>
  <verify>cd frontend; $env:VITE_API_URL="https://bharath-painters-api.onrender.com/api"; npm.cmd run build</verify>
  <done>Clicking a quick room preset or room card navigates straight into measuring without extra intermediate dialogs.</done>
</task>

## Success Criteria
- [ ] Zero empty tables or duplicate 0 sq.ft cards shown before the first measurement is added.
- [ ] Contractor can create and enter a room in a single tap.
