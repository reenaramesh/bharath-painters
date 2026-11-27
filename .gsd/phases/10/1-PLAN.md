---
phase: 10
plan: 1
wave: 1
---

# Plan 10.1: Compact Mobile Line Cards & Edge-to-Edge Quotation Preview

## Objective
Fix the clumsy, overly tall mobile layout inside **Quotation Preview** (`Preview only · Not yet saved`) shown in the user's screenshots by replacing the vertical 6-row `<dl>` field dump in read-only `QuotationDocumentItems` with compact Swiss Slate + Orange mobile summary cards and making `QuotationPreviewDialog` full-bleed on phones with unified palette styling.

## Context
- `frontend/src/pages/QuotationBuilder.jsx` (`QuotationPreviewDialog`)
- `frontend/src/components/QuotationDocumentItems.jsx`
- `frontend/src/components/quotation-document-items.css`

## Tasks

<task type="auto">
  <name>Compact mobile line-item card layout in QuotationDocumentItems</name>
  <files>
    frontend/src/components/QuotationDocumentItems.jsx
    frontend/src/components/quotation-document-items.css
  </files>
  <action>
    - Replace the tall 8-row `<dl>` fallback rendered when `!onView` inside `QuotationDocumentItems.jsx` (used by `QuotationPreviewDialog` and `QuotationDetail`) with a clean, compact mobile line card layout:
      - Header row: Item index + Room/Area pill + Work Category badge on the left, Total (`cells[7]`) aligned right with `tabular-nums`.
      - Main body: Work Description in crisp 14px medium/semibold text, plus compact muted subtitle for `Brand / Product` and `Coats`.
      - Compact footer strip: 3-column metric bar (`Sq.ft` | `Rate` | `Total`) inside a subtle `#f8fafc` bar with crisp borders.
    - Keep `data-mobile-table="keep"` desktop table unchanged and preserve optional toggle checkboxes / tenant badges / tap-to-view button behavior when `onView` is passed.
    - Align `.quotation-document-mobile-group-header` and table header colors from legacy indigo/blue (`#5740ec`, `#eef2ff`) to Swiss Slate + Orange tokens (`#0F172A`, `#f8fafc`, `#EA580C`), preserving trade-specific left border accents.
  </action>
  <verify>
    cd frontend; $env:VITE_API_URL="https://bharath-painters-api.onrender.com/api"; npm.cmd run lint; node --test src/utils/groupedQuotationDraft.integration.test.mjs
  </verify>
  <done>
    Each item inside Quotation Preview fits comfortably in ~140-160px on 375px screens with clear hierarchy (Room, Description, Brand/Coats, Sq.ft × Rate = Total) and zero awkward spacing.
  </done>
</task>

<task type="auto">
  <name>Make QuotationPreviewDialog edge-to-edge on mobile and unify Swiss Slate + Orange palette</name>
  <files>
    frontend/src/pages/QuotationBuilder.jsx
  </files>
  <action>
    - Change outer `<dialog>` in `QuotationPreviewDialog` from `p-2 sm:p-6` to `p-0 sm:p-6` and inner `.bp-quotation-dialog` to `rounded-none sm:rounded-2xl` so mobile preview uses 100% viewport width without awkward outer gaps.
    - Make `Prepared for` & `Property` cards compact (`p-3 sm:p-4` in a 2-column grid on `grid-cols-1 min-[420px]:grid-cols-2` or compact single-line labels) so Services and Rates start right away on mobile.
    - Replace legacy blue classes inside `QuotationPreviewDialog`:
      - `Services and rates` banner: `bg-[#0F172A] text-white` with `text-orange-300` subtitle (instead of `bg-blue-950` / `text-blue-200`).
      - `Quotation total` box: `bg-[#0F172A] text-white` with `text-orange-400` grand total (instead of `bg-[#245b75]`).
  </action>
  <verify>
    cd frontend; $env:VITE_API_URL="https://bharath-painters-api.onrender.com/api"; npm.cmd run lint; npm.cmd run typecheck; npm.cmd run test:contracts; node --test src/utils/groupedQuotationDraft.integration.test.mjs src/utils/quotationRecovery.test.mjs src/utils/quotationPhase3.test.mjs src/utils/groupedQuotation.test.mjs src/utils/salesHandoffs.test.mjs src/utils/propertyDetailLoad.test.mjs src/utils/workflowAttention.test.mjs src/utils/batchServiceParser.test.mjs src/utils/serviceHeadingResolver.test.mjs src/config/navigation.test.mjs; npm.cmd run build
  </verify>
  <done>
    Mobile Quotation Preview renders full-width edge-to-edge with compact customer/property cards, crisp item cards, unified Swiss Slate + Orange styling, and passing tests/build.
  </done>
</task>

## Success Criteria
- [ ] Read-only mobile items inside `Quotation Preview` render compact horizontal summary cards instead of 6+ stretched `<dl>` rows.
- [ ] `QuotationPreviewDialog` fills mobile screens edge-to-edge with compact Customer/Property headers and Swiss Slate + Orange `Services and rates` & `Quotation total` blocks.
- [ ] Full `lint`, `typecheck`, `test:contracts`, `node --test`, and `vite build` pass.
