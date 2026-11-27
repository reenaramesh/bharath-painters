# Responsive UI Design Implementation Plan

> **For agentic workers:** Use executing-plans to implement this plan task-by-task. Track the checkboxes below.

**Goal:** Make Bharath Apps popups, form placeholders, tables, and cards consistent and readable across phone, tablet, and desktop views.

**Architecture:** Extend existing `--bp-*` tokens and shared UI controls. Migrate representative screens first, preserving their handlers, calculations, data, API payloads, role permissions, and navigation. Keep responsive decisions local to components rather than adding broad CSS overrides.

**Tech Stack:** React, Vite, Tailwind CSS, Lucide React, existing Django REST API.

## Scope and evidence

This is a source-based audit and proposed design, not a completed visual audit. No approved reference or authenticated screenshot was supplied. No application code was changed for this plan. The separate `mobile/` application is outside scope.

Inspected shared Dialog, BottomSheet, Input, and Card components; QuotationLineItemPopup and its stylesheet; global tokens and mobile responsive rules; customer, property, quotation list and quotation builder source patterns.

Findings:

- `components/ui/BottomSheet.jsx` passes a ref object to both `aria-labelledby` and `id`; replace with a stable `useId()` string. Its custom overlay also needs background interaction isolation and a reliable focus trap.
- `components/ui/Dialog.jsx` uses the title text as the element ID; use an independent unique ID to prevent collisions and invalid space-containing references.
- Shared overlays and the quotation popup have separate implementations and sizing rules. Align their appearance without changing draft retention or dismissal behavior.
- Quotation mobile item metadata is 11px and titles are 13px in `quotation-line-item-popup.css`; increase readability while preserving all content.
- Customer desktop tables have a 960px minimum width, quotation tables 1040px, and property tables up to 1100px. Customers already have a separate phone presentation; inspect other runtime transformations before deciding which layouts to migrate.
- Existing global tokens provide a sound foundation, but custom Tailwind colours and local dimensions require a scoped consistency pass.

## Proposed visual system

Keep the current blue `#176b9b` primary colour, pale canvas, white surfaces, dark text, and Lucide icons. Use existing 4/8/12/16/24/32px spacing, 12px controls/cards, and 16px panels. Reserve shadows for overlays and restrained surface separation. Keep body text 16px, supporting text 14px, and nonessential metadata at least 12px. Confirm the actual loaded font before selecting typography.

| Element | Phone: 360–430px | Tablet: 768px | Desktop: 1440px |
| --- | --- | --- | --- |
| Short popup | Compact dialog; simple choice sheet where appropriate | Centered dialog | Centered dialog, about 480–560px wide |
| Long edit form | Full-height dialog, one field column, visible footer | Spacious dialog; two columns only when readable | 640–800px dialog with grouped fields |
| Record collection | Compact labeled rows/cards and explicit detail action | Table only if useful columns fit | Aligned table with filter toolbar |
| Financial comparison | Labeled contained scroll or item detail popup | Contained table scroll if needed | Table with right-aligned amounts and totals |
| Cards | One column, 16px padding | Two columns when content fits | Content-driven grid, 20–24px padding |

Breakpoints must follow content fit; do not force every tablet into a desktop table.

Form rules: persistent labels, short example placeholders, helper text for instructions, and inline errors. Examples: “e.g. Living room”, “Search customers by name or mobile”, and “Select service”. Do not put mandatory information only in placeholders. Keep inputs at least 44px tall and phone text 16px. Differentiate editable, disabled, read-only, empty, focused, and invalid states.

Card rules: title and status first, key business value next, supporting details below, actions last. Use bordered sections for grouped fields rather than nested cards. Show full values through wrapping or a discoverable detail view. Status includes text and never depends only on colour.

## Implementation sequence

### Task 1: Capture representative baselines

**Files:** existing `frontend/src/pages/{Customers,Properties,Quotations,QuotationBuilder}.jsx`; screenshot artifacts under `qa/responsive-ui-design/`.

- [ ] Inventory popup callers and list variants, including role-specific actions, search, filters, sorting, pagination, totals, draft retention, and empty/loading/error states.
- [ ] Capture authenticated views at 360, 390, 430, 768, and 1440px using authorized local sessions. Inspect screenshots and open popups; document any missing access.
- [ ] Compare the proposed rules with actual content and confirm component-specific breakpoints.

### Task 2: Correct and unify popup foundations

**Modify:** `frontend/src/components/ui/Dialog.jsx`, `BottomSheet.jsx`, `frontend/src/index.css`; review callers before shared changes.

- [ ] Reproduce heading association and keyboard behavior; add meaningful regression coverage for IDs, focus entry/return, background isolation, and Escape.
- [ ] Use unique heading IDs and reliable dialog semantics. Keep simple dialogs centered; use sheets for brief choices and full-height phone dialogs for long forms.
- [ ] Separate fixed header/footer from the scrolling body; ensure the last field remains reachable with the phone keyboard open and safe-area padding applied.
- [ ] Preserve existing protection against accidental dismissal and draft loss; map confirmation requirements per caller.

### Task 3: Normalize forms and placeholders

**Modify:** `frontend/src/components/ui/Input.jsx`, applicable control CSS in `frontend/src/index.css`, then scoped fields in `frontend/src/pages/QuotationBuilder.jsx`.

- [ ] Reuse label/helper/error associations already present in shared Input.
- [ ] Standardize control height, text, padding, placeholder colour, focus, and validation appearance; verify contrast in supported appearance themes.
- [ ] Add explicit names to search and filter controls; use suitable input types, input modes, and autocomplete without changing validation or payloads.
- [ ] Verify required, optional, read-only, disabled, long-label, and server-error states while preserving entered values.

### Task 4: Pilot quotation cards and item popup

**Modify:** `frontend/src/components/QuotationLineItemPopup.jsx`, `quotation-line-item-popup.css`, and scoped quotation builder styles/callers as needed.

- [ ] Increase item title/supporting text readability and align amount, quantity, scope, and status consistently.
- [ ] Group popup content into service details, measurement/quantity, pricing, and summary where applicable.
- [ ] Keep totals and primary action easy to locate; preserve lump-sum and calculated-item behavior, edits, Save Draft, and every existing field.
- [ ] Verify focus containment for textareas and custom controls, long descriptions, large rupee amounts, and keyboard scrolling.

### Task 5: Align list tables and cards

**Modify:** `frontend/src/pages/Customers.jsx`, `Properties.jsx`, `Quotations.jsx`; adjust only relevant rules in `frontend/src/styles/mobile-responsive.css`.

- [ ] Use the customer phone/desktop split as a starting point, checking its completeness before reuse.
- [ ] Standardize desktop headers, row spacing, status badges, numeric alignment, and action placement. Preserve filter and pagination state across view changes.
- [ ] Present phone records with labeled essentials and access to every remaining field/action. Keep comparison tables in an explicitly labeled scroll region when reflow would weaken the task.
- [ ] Distinguish no records from no filter matches; provide clear next actions, content-shaped loading placeholders, and retry controls for failures.

### Task 6: Validate and expand

- [ ] Inspect all five target widths, short landscape viewports, phone keyboard, long names, translated labels, and empty/loading/error states.
- [ ] Check page overflow, footer overlap, 44px targets, keyboard navigation, screen-reader names, and light/dark or other supported themes.
- [ ] Run `npm run build` and `npm run lint` from `frontend`; run existing targeted popup, draft, and quotation tests selected from current scripts. Record actual results and pre-existing failures separately.
- [ ] Exercise existing customer, contractor, and admin permissions and API flows with authorized local test data.
- [ ] Review pilot screenshots before extending the same patterns to invoices, work orders, network lists, and remaining popup callers.

## Acceptance criteria

No page-level horizontal overflow at phone widths; no covered inputs or footer actions; all values and actions reachable; consistent labels and component hierarchy; accessible popup naming and focus; no lost draft input or changed totals; unchanged API contracts and permissions. Every shipped screen has inspected screenshots and behavior evidence. Audit gaps remain explicitly recorded until verified.
