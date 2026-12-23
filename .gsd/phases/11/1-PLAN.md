---
phase: 11
plan: 1
wave: 1
---

# Plan 11.1: Step 1 — Minimal Customer & Property Setup + One-Click Jump to Measurements

## Objective
Make Step 1 of creating a quotation fast, minimal, and self-explanatory on `/quotations` and `/quotations/new` (`/quotations/new-measured`): contractors see only **Customer (Mobile + Name)** and **Property (Name + Address)** first (with optional details collapsed under **"More details"**), can still pick existing records quickly, and jump straight to Room Measurements with one click (`Save & Measure Rooms →`). Direct Price (`/quotations/new-manual`) and Fast 1-Screen Pad (`/quotations/quick`) stay reachable as smaller secondary links.

## Context
- `.gsd/SPEC.md`
- `.agents/skills/quotation-domain/SKILL.md`
- `frontend/src/pages/Quotations.jsx`
- `frontend/src/pages/QuotationBuilder.jsx`
- `frontend/src/components/PropertyForm.jsx`
- `frontend/src/components/CustomerConnectionFlow.jsx`
- `frontend/src/utils/groupedQuotationDraft.integration.test.mjs`
- `backend/quotations/models.py` (lines 1238-1270 confirm `name`, `flat_number`, `block_name`, `address`, `city`, `pincode`, `google_maps_url` are `blank=True`)
- `backend/quotations/serializers.py` (lines 324-391 confirm `mobile` is required on Customer create and `CONNECTED` link is required before creating Property; no backend schema changes needed)

## Tasks

<task type="auto">
  <name>Promote the 3-step quotation flow on /quotations with secondary links for Direct Price and Fast Pad</name>
  <files>frontend/src/pages/Quotations.jsx</files>
  <action>
    - Keep all existing routes (`/quotations/new-measured`, `/quotations/new-manual`, `/quotations/quick`, `/quotations/:id`), status KPI summary cards, search/date/sort filters, desktop table, and mobile cards intact.
    - Replace the two equal-weight hero cards and 3 competing header buttons with:
      - One primary header button: **`New Quotation`** (`to="/quotations/new-measured"`, Swiss Orange `#EA580C`, `min-h-[44px]`).
      - Clean secondary link row beside/below it (smaller visual weight, still `min-h-[44px]` touch targets):
        - **`Direct Price (No Measurements)`** (`to="/quotations/new-manual"`)
        - **`Fast 1-Screen Pad`** (`to="/quotations/quick"`)
      - A calm 3-step visual strip (replacing the 2-card chooser) explaining the default flow in plain visitor/user language:
        1. **`1. Customer & Property`** — Add name, mobile & site address
        2. **`2. Measure Rooms`** — Enter wall, ceiling & opening sizes
        3. **`3. Calculate Quote`** — Pick paint & ₹ rate per sq.ft
    - Update the EmptyState CTAs to match (`New Quotation` primary, `Direct Price` secondary).
    - Enforce `44px` minimum tap targets and zero horizontal overflow at `375px` width.
  </action>
  <verify>cd frontend; npm.cmd run lint; npm.cmd run typecheck</verify>
  <done>`/quotations` presents `New Quotation` as the single primary action with the 3-step summary strip, while `Direct Price (No Measurements)` and `Fast 1-Screen Pad` remain accessible as smaller secondary links.</done>
</task>

<task type="auto">
  <name>Add minimal inline Customer & Property step with duplicate-mobile check and one-click Measure Rooms jump</name>
  <files>
    frontend/src/utils/quickCustomerProperty.js
    frontend/src/utils/quickCustomerProperty.test.mjs
    frontend/src/components/QuickCustomerPropertyStep.jsx
    frontend/src/pages/QuotationBuilder.jsx
    frontend/src/utils/groupedQuotationDraft.integration.test.mjs
  </files>
  <action>
    - Create `frontend/src/utils/quickCustomerProperty.js` with pure helpers:
      - `validateQuickCustomerProperty(draft, { needCustomer, needProperty })` returning clear field errors (`mobile`, `customerName`, `propertyName`, `address`, `unitDetails`) without silently dropping input.
      - `splitUnitDetails(value)` (shared flat/block comma parser with max-length checks matching `PropertyForm.jsx`).
      - `buildPropertyPayload(draft, customerId)` producing the exact `POST /quotations/properties/` payload (never setting server-owned fields like `contractor`/`connection`).
    - Create `frontend/src/utils/quickCustomerProperty.test.mjs` testing:
      - Missing customer mobile / name rejected with field errors.
      - Missing property name / address rejected with field errors.
      - Optional fields (`flat_number`, `block_name`, `city`, `pincode`, `google_maps_url`) allowed empty.
      - Oversized `flat_number` (>50) or `block_name` (>100) rejected.
      - Selecting an existing customer skips customer validation and only requires property fields.
    - Create `frontend/src/components/QuickCustomerPropertyStep.jsx` (Swiss Slate + Orange, `44px+` tap targets, `16px` mobile inputs, `inputMode="tel"` for mobile):
      - Provides an unobtrusive mode toggle between **`Use Existing`** (keeps existing searchable customer input, recent customer chips, property dropdown) and **`+ New Customer & Property`** (inline minimal form, no nested popup modals!):
        - Visible immediately: `Customer mobile *`, `Customer name *`, `Property name *`, `Address *`.
        - Collapsed inside `<details>` labeled **`More details (optional)`**: `Flat / Block / Tower`, `City`, `Pincode`, `Property type`, `Measurement unit`, `Google Maps link` (reusing `POST /accounts/profile-card/projects/map-lookup/`).
      - Before calling `POST /quotations/customers/`, call `POST /quotations/customers/lookup-contact/` with the trimmed mobile:
        - If `state === "FOUND"` and `can_use`: halt creation, show inline notice with the existing customer's name/mobile and a 1-tap **`Use existing customer`** button (never silently overwrite an existing customer!).
        - If `state === "UNAVAILABLE"` or (`state === "FOUND"` and `!can_use`): show inline alert and block submission.
        - If `state === "NEW"`: call `POST /quotations/customers/` with `{ name, mobile, only_if_new_contact: true }`; guard against race condition where `already_saved` returns true or `connection_status !== "CONNECTED"`.
      - Once customer is resolved/created, call `POST /quotations/properties/` with `buildPropertyPayload(...)`, disable submit buttons while in-flight to prevent duplicates, and call `onCreatedAndMeasure({ customer, property })`.
    - Wire `QuickCustomerPropertyStep` into `frontend/src/pages/QuotationBuilder.jsx` Step 0:
      - Show clear plain-language Step 0 heading **`1. Customer & Property`** (and remove the big duplicate 2-card mode switcher when already on `/quotations/new-measured` or `/quotations/new-manual`, keeping a compact link `"Use Direct Price (no measurements) →"` / `"Use Room Measurements instead →"` so Step 1 stays uncluttered).
      - When `onCreatedAndMeasure` succeeds, navigate straight to `/properties/${property.id}/measurements?new=1&from=quotation` (one-click jump!).
      - Keep `sourceLocked` readonly behavior, `id="quotation-area-calculation"` dropdown, and `"Saved customer"` recent chip rendered so `groupedQuotationDraft.integration.test.mjs` stays green.
      - When an existing property is selected and has saved measurements, show **`Continue to Calculate Quote →`** (primary) alongside **`Add / Edit Measurements`** (secondary).
      - Add `QuickCustomerPropertyStep` stub export and import replacement to `frontend/src/utils/groupedQuotationDraft.integration.test.mjs` (lines 34 and 40).
  </action>
  <verify>cd frontend; node --test src/utils/quickCustomerProperty.test.mjs src/utils/groupedQuotationDraft.integration.test.mjs; npm.cmd run lint; npm.cmd run typecheck</verify>
  <done>New customers & properties can be added inline using only 4 visible fields (`Mobile`, `Name`, `Property name`, `Address`), duplicate mobiles are handled safely via `lookup-contact/`, saving jumps directly to `/properties/:id/measurements?new=1&from=quotation`, and all unit & integration tests pass.</done>
</task>

<task type="auto">
  <name>Collapse Flat/Block, City, and Pincode into More details inside PropertyForm</name>
  <files>frontend/src/components/PropertyForm.jsx</files>
  <action>
    - Move `Flat / Block / Tower`, `City`, and `Pincode` fields inside the existing `<details ref={optionalDetails}>` (`More details — optional`) section, leaving only **`Property/project name *`** and **`Address *`** immediately visible (plus the customer header/picker when no `initialCustomer` is passed).
    - Expand `optionalFields` array on line 9 to include `"flat_number"`, `"block_name"`, `"city"`, `"pincode"` so any server validation error on those fields automatically opens `"More details"`.
    - Preserve existing `onInvalidCapture` auto-open behavior, apartment autocomplete, Google Maps lookup, `unitDetailsPayload`, and focus management.
    - Keep `City` and `Pincode` optional (matching `models.py` `blank=True`).
  </action>
  <verify>cd frontend; npm.cmd run lint; npm.cmd run typecheck; npm.cmd run build</verify>
  <done>`PropertyForm` shows only `Property/project name *` and `Address *` initially across the app, while `Flat / Block / Tower`, `City`, `Pincode`, `Google Maps link`, `Type`, and `Unit` live cleanly inside `More details — optional` and auto-expand on validation errors.</done>
</task>

## Success Criteria
- [ ] `/quotations` has one primary `New Quotation` button, a clear 3-step banner, and smaller secondary links for `Direct Price (No Measurements)` and `Fast 1-Screen Pad`.
- [ ] Step 1 (`Customer & Property`) shows only `Customer mobile`, `Customer name`, `Property name`, and `Address` first, with optional fields collapsed under `More details (optional)`.
- [ ] Submitting a new Customer & Property safely checks duplicates via `lookup-contact/`, prevents double-submit, and jumps in one click to `/properties/:id/measurements?new=1&from=quotation`.
- [ ] `PropertyForm.jsx` matches the same minimal-first field layout.
- [ ] `quickCustomerProperty.test.mjs`, `groupedQuotationDraft.integration.test.mjs`, `oxlint`, `typecheck`, and `vite build` pass.
