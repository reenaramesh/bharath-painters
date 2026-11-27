---
phase: 5
plan: 1
wave: 1
---

# Plan 5.1: Clear 2-Variety Quotation Chooser & Plain Step 0 Flow

## Objective
Make it unmistakable for any painting contractor or site labour to choose between **With Measurements (Room Sq.ft)** and **Without Measurements (Direct / Fixed Price)** on `/quotations` and right at the top of Step 0 in `/quotations/new`, replacing accounting jargon (`Area Calculation`, `Lump Sum Quotation`, `Live Quote Pad` ambiguity) with plain, everyday terms while preserving all existing routes and integration test IDs.

## Context
- `.agents/skills/quotation-domain/SKILL.md`
- `frontend/src/pages/Quotations.jsx`
- `frontend/src/pages/QuotationBuilder.jsx`
- `frontend/src/utils/groupedQuotationDraft.integration.test.mjs`

## Tasks

<task type="auto">
  <name>Show a clear 2-option Quotation Type chooser banner & actions on Quotations list page</name>
  <files>frontend/src/pages/Quotations.jsx</files>
  <action>
    - Keep `/quotations/quick` and `/quotations/new` routes accessible, and replace vague top actions (`Live Quote Pad`, `Create quotation`) + empty state with plain-English actions tuned for blue-collar users:
      - Primary CTA card/buttons right at the top of `Quotations.jsx` (and inside EmptyState):
        1. **Quote With Measurements** (`to="/quotations/new-measured"`) — subtitle: *"Use saved room walls, ceiling & sq.ft"* (`min-h-[44px]`, Swiss Orange accent icon).
        2. **Quote Without Measurements** (`to="/quotations/new-manual"`) — subtitle: *"Enter fixed room or job prices directly"* (`min-h-[44px]`).
        3. Keep compact link/button to **Fast 1-Screen Pad** (`to="/quotations/quick"`, subtitle *"Quick single-screen estimate"*) so existing workflows remain reachable without cluttering the two core varieties.
    - Keep all 7 status KPI filter cards, search box, desktop table, and mobile card layout intact.
  </action>
  <verify>cd frontend; $env:VITE_API_URL="https://bharath-painters-api.onrender.com/api"; npm.cmd run lint; npm.cmd run typecheck</verify>
  <done>`/quotations` shows the two quotation varieties side by side in plain words with 44px+ tap targets and zero ambiguity.</done>
</task>

<task type="auto">
  <name>Move Quotation Type cards to top of Step 0 in QuotationBuilder and plain-language labels</name>
  <files>frontend/src/pages/QuotationBuilder.jsx</files>
  <action>
    - In `QuotationBuilder.jsx` Step 0:
      - Render the **2-Variety Type Chooser** (`1. How do you want to make this quote?`) ABOVE Customer & Property (still disabled when `sourceLocked`), using clear everyday copy and Swiss Slate/Orange active styling:
        - Card 1 (`useMeasurements === true`): **"With Measurements"** — *"Pulls room walls, ceilings & sq.ft automatically"*
        - Card 2 (`useMeasurements === false`): **"Without Measurements"** — *"Write direct work items & fixed prices (no measuring needed)"*
      - Replace technical jargon across `QuotationBuilder.jsx`:
        - Step bar labels:
          - With measurements: `["1. Customer & Rooms", "2. Paint & Rate", "3. Total & Send"]`
          - Without measurements: `["1. Customer & Type", "2. Work & Price", "3. Total & Send"]`
        - Rename `"Area Calculation *"` label (for `id="quotation-area-calculation"`) to `"Saved Room Measurement *"`, and update helper/validation copy (`"Select a saved Room Measurement or switch to Without Measurements."` instead of `"Select a saved Area Calculation or choose Lump Sum Quotation."`).
        - Preserve `"Review & Finalize"` heading text and `"Measurement version {version}"` on Step 2, plus `id="quotation-area-calculation"` and `"Saved customer"` chip structure so `groupedQuotationDraft.integration.test.mjs` continues passing cleanly.
  </action>
  <verify>cd frontend; $env:VITE_API_URL="https://bharath-painters-api.onrender.com/api"; node --test src/utils/groupedQuotationDraft.integration.test.mjs src/utils/quotationDraftPermissions.integration.test.mjs</verify>
  <done>Workers immediately pick With vs Without Measurements at the top of Step 0 using everyday painting language; all integration tests stay green.</done>
</task>

## Success Criteria
- [ ] `/quotations` clearly displays With Measurements vs Without Measurements options.
- [ ] `QuotationBuilder` Step 0 places the 2-option selector first with plain words (`With Measurements` vs `Without Measurements`).
- [ ] No `"Area Calculation"` or `"Lump Sum Quotation"` jargon remains visible to workers.
