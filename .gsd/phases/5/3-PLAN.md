---
phase: 5
plan: 3
wave: 2
---

# Plan 5.3: Simple Without-Measurements Flow & Regression Verification

## Objective
Ensure the **Without Measurements** quotation experience (`QuotationBuilder` with `useMeasurements === false` and `QuickQuotePad.jsx`) feels simple, mobile-first, and jargon-free for blue-collar contractors/labours entering fixed room/job prices, then run the full frontend test & production build verification suite.

## Context
- `.agents/skills/quotation-domain/SKILL.md`
- `frontend/src/pages/QuotationBuilder.jsx`
- `frontend/src/pages/QuickQuotePad.jsx`
- `frontend/src/utils/quotationDraftPermissions.integration.test.mjs`
- `frontend/src/utils/salesHandoffs.test.mjs`

## Tasks

<task type="auto">
  <name>Simplify Without-Measurements work item dialogs, labels, and quick add presets</name>
  <files>frontend/src/pages/QuotationBuilder.jsx, frontend/src/pages/QuickQuotePad.jsx</files>
  <action>
    - In `QuotationBuilder.jsx` (`MobileRateDialog` and Step 1/2 labels when `lumpsum === true` / `!useMeasurements`):
      - Rename technical labels to plain everyday terms:
        - `"MOU *"` → `"Unit (Job / Sq.ft / Room) *"` (`aria-label="MOU"` preserved or cleanly paired so accessibility & existing queries remain safe).
        - `"Surface Category"` (`aria-label="Lumpsum Surface Category"`) → `"Where is the work? (Optional)"`.
        - `"Work materials and specifications"` → `"Rooms, Work & Prices"`.
        - `"Notes"` → `"Notes for Customer"`, `"Work duration"` → `"Estimated Days of Work"`.
      - Add plain helper guidance on Step 1 when `!useMeasurements`: *"Add each room or job below (for example: Hall Painting – ₹12,000, Balcony Waterproofing – ₹3,500)."*
      - Verify all inputs (`quantity`, `rate`, `coats`, room presets) have `min-h-[44px]`, `inputMode="decimal"` on number boxes, and instant ₹ line total preview (`Amount: ₹...`).
    - In `QuickQuotePad.jsx`:
      - Update subtitle & navigation pill to clarify its role cleanly as **"Fast 1-Screen Direct Quote (Without Measurements)"**, and make the top link say **"Need to quote using saved room measurements? Switch to Measured Quote →"** (`to="/quotations/new-measured"`).
  </action>
  <verify>cd frontend; $env:VITE_API_URL="https://bharath-painters-api.onrender.com/api"; npm.cmd run lint; npm.cmd run typecheck; npm.cmd run test:contracts</verify>
  <done>Without-Measurements entry uses plain room/work language, clear decimal keypads, 44px+ buttons, and clear cross-links back to Measured Quotes.</done>
</task>

<task type="auto">
  <name>Full frontend verification: unit, integration, contract tests & production build</name>
  <files>frontend/src/utils/groupedQuotationDraft.integration.test.mjs</files>
  <action>
    - Add or update test coverage in `frontend/src/utils/` (e.g., verify Step 0 renders both `With Measurements` and `Without Measurements` choices and measurement carryover summary, while ensuring all existing `groupedQuotationDraft.integration.test.mjs` & `quotationDraftPermissions.integration.test.mjs` & `salesHandoffs` tests pass unchanged).
    - Run full frontend check suite:
      1. `npm.cmd run lint`
      2. `npm.cmd run typecheck`
      3. `npm.cmd run test:contracts`
      4. `node --test` across all quotation & navigation tests
      5. `npm.cmd run build` with `VITE_API_URL="https://bharath-painters-api.onrender.com/api"`.
  </action>
  <verify>cd frontend; $env:VITE_API_URL="https://bharath-painters-api.onrender.com/api"; npm.cmd run lint; npm.cmd run typecheck; npm.cmd run test:contracts; node --test src/utils/groupedQuotationDraft.integration.test.mjs src/utils/quotationDraftPermissions.integration.test.mjs src/utils/quotationRecovery.test.mjs src/utils/quotationPhase3.test.mjs src/utils/salesHandoffs.test.mjs src/config/navigation.test.mjs; npm.cmd run build</verify>
  <done>Zero lint/type errors, all unit + integration + contract tests pass, and Vite production bundle builds cleanly.</done>
</task>

## Success Criteria
- [ ] Without-Measurements quotes use friendly everyday terms (`Unit`, `Where is the work?`, `Work Type`, `Estimated Days`).
- [ ] Cross-navigation between Measured Quote, Manual Direct Quote, and Quick Quote Pad is unmistakable.
- [ ] All frontend lint, typecheck, contract, integration tests, and build pass with exit code 0.
