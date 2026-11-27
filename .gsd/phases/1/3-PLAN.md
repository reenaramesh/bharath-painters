---
phase: 1
plan: 3
wave: 2
gap_closure: false
---

# Plan 1.3: Friendly Labels, Project Journey Stepper & Guided Empty States

## Objective
Make every core workflow self-explanatory for non-technical contractors, homeowners, and painters by adding a visual 7-step Project Journey bar, plain-English copy, and friendly empty states with 1-click next actions.

## Context
- `.gsd/SPEC.md`
- `frontend/src/components/ProjectJourneyStepper.jsx` (new)
- `frontend/src/pages/CustomerDetail.jsx`
- `frontend/src/pages/CustomerPropertyDetail.jsx`
- `frontend/src/pages/WorkSchedules.jsx`
- `frontend/src/pages/SiteVisits.jsx`

## Tasks

<task type="auto">
  <name>Create reusable ProjectJourneyStepper and embed in Customer & Project screens</name>
  <files>
    frontend/src/components/ProjectJourneyStepper.jsx
    frontend/src/pages/CustomerDetail.jsx
    frontend/src/pages/CustomerPropertyDetail.jsx
    frontend/src/pages/WorkSchedules.jsx
  </files>
  <action>
    1. Build a responsive `ProjectJourneyStepper` component showing the 7 plain-English milestones:
       `1. Connected → 2. Site Visit → 3. Measured → 4. Quoted → 5. Work Live → 6. Sign-Off → 7. Paid`.
    2. Highlight the current step with clear status colors (`emerald` completed, `brand` current, `slate` upcoming) and a single plain-sentence hint ("Next step: Schedule a site visit or add room measurements").
    3. Render it cleanly on `CustomerPropertyDetail.jsx` and expanded cards in `WorkSchedules.jsx`, wrapping gracefully on 390px mobile screens.
  </action>
  <verify>
    cd frontend && npm.cmd run lint && npm.cmd run typecheck
  </verify>
  <done>
    Homeowners and contractors see exact project progress and the next step at a glance on desktop and mobile.
  </done>
</task>

<task type="auto">
  <name>Replace technical jargon in headings/empty states across core pages</name>
  <files>
    frontend/src/pages/SiteVisits.jsx
    frontend/src/pages/WorkSchedules.jsx
    frontend/src/pages/PainterAssignments.jsx
    frontend/src/pages/LabourFeed.jsx
  </files>
  <action>
    1. Review and simplify headings, subtitles, and empty states into warm, clear language:
       - `Area Calculation` UI labels -> `Room Measurements` (preserving API payloads & backend fields).
       - `In-house Applicators` UI labels -> `My Staff & Painters`.
       - `Contractor-authorized dates — portal approval not required` -> `Fast-track schedule (agreed offline)`.
    2. Ensure every empty state explains *why* it's empty and provides 1 clear action button (e.g., "No site visits today — Schedule a visit").
    3. Run full frontend test suite + lint + build to confirm zero regressions.
  </action>
  <verify>
    cd frontend && $env:VITE_API_URL="https://bharath-painters-api.onrender.com/api" && npm.cmd run lint && npm.cmd run typecheck && npm.cmd run test:contracts && node --test src/config/navigation.test.mjs src/utils/appTheme.test.mjs src/config/routePresentation.test.mjs && npm.cmd run build
  </verify>
  <done>
    All UI copy is plain and friendly, every empty state has a clear CTA, and all frontend checks & builds pass.
  </done>
</task>

## Must-Haves
- [ ] Visual 7-step `ProjectJourneyStepper` renders cleanly on Desktop (`1440px`) and Mobile (`390px`).
- [ ] Plain-language copy replaces internal technical jargon without breaking any backend API contract.

## Success Criteria
- [ ] All frontend lint, typecheck, contract tests, navigation tests, and production build pass.
