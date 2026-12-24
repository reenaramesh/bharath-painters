---
milestone: Friendly UI & UX Simplification
version: 1.0.0
updated: 2026-11-27T14:22:00+05:30
---

# Roadmap

> **Current Phase:** 12 - HomeRefix CRM Hub & Property Management Inspection Dashboard
> **Status:** planned

## Must-Haves (from SPEC)

- [x] Reduce sidebar & mobile navigation clutter into clean task hubs without breaking existing routes.
- [x] Simplify Contractor and Customer home dashboards to a calm 3-block layout.
- [x] Replace technical jargon with plain-English labels, friendly empty states, and a visual Project Journey tracker.
- [x] Slim desktop & mobile side menu to <= 9 primary plain-language links that fit without scrolling, eliminate redundant footer/search/accordion chrome, and route sub-pages into top workspace tabs.
- [x] Enforce Swiss Slate + Orange (`#EA580C`) & Obsidian Pro sidebar styling over legacy blue `contractor-saas-pilot.css` overrides.
- [x] Streamline `/properties/:id/measurements` into a fast 3-step room-by-room flow (`Add room -> Measure surfaces & deductions -> Save & Quote`) with 1-tap room/surface presets, no dead-end empty states, and Swiss Orange theme styling.
- [x] Eliminate repeated `Length / Height / Count` labels and staggered input heights in `SurfaceTab`, auto-carry Wall Height across rows, and compact `DeductionDialog` into a no-scroll single-screen mobile sheet.
- [x] Make `/quotations` and `/quotations/new` unmistakable for blue-collar contractors & labours by separating **With Measurements** vs **Without Measurements** in plain everyday terms, auto-carrying saved room sq.ft from Measurements into 1-tap paint/rate cards, and simplifying Direct/Fixed-Price quotes without technical jargon (`Area Calculation`, `Lump Sum`, `MOU`).
- [x] Eliminate clumsy, over-crowded multi-theme boxes on `/quotations/new-manual` (`SingleLineServiceQuickAdd`, `QuotationWorkItemSummary`, `MobileRateDialog`): one calm Swiss Slate + Orange quick-add form, 1-tap painting work chips, optional collapsible extras, clean item rows without `"Not specified"` / `"MOU"` spam, and direct Edit/Delete buttons.
- [x] Add a `Brand` dropdown directly to `SingleLineServiceQuickAdd` (`Add Work or Room Price`) and remove the 8 extra paperwork fields (`Valid until`, `Notes for customer`, `Prepared by`, `Inspected by`, `Estimated Days of Work`, `Product details`, `Terms and conditions`, `Show product key features`) from Step 3 of `QuotationBuilder`.
- [x] Fix alignment & layout in `MobileRateDialog` (`Edit Item` modal) and `quotation-line-item-popup.css`: make `Description` full-width with top-aligned/clean input padding, align `Quantity`, `Unit`, and `Rate (₹)` into a clean 3-column grid, put `+ Add new room` inline beside `Room / Area`, fix `Search` icon vertical centering (`mt-1.5` on wrapper), and fix mobile card title stacking & preset carousel in `QuotationWorkItemSummary` / `SingleLineServiceQuickAdd`.

---

## Phases

### Phase 1: Clear, Friendly & Understandable UI Overhaul
**Status:** ✅ Complete
**Objective:** Eliminate visual clutter, simplify navigation, calm the home dashboards, and introduce plain-language guided flows across Web and Mobile.

**Plans:**
- [x] Plan 1.1: Plain-Language Navigation Consolidation & Bug Fix (wave 1)
- [x] Plan 1.2: Calm 3-Block Home Dashboards & Mobile Chrome Cleanup (wave 1)
- [x] Plan 1.3: Friendly Labels, Project Journey Stepper & Guided Empty States (wave 2)

### Phase 2: Simple, Self-Explanatory Side Menu & Hub Consolidation
**Status:** ✅ Complete
**Objective:** Make the side menu effortless to scan in 1 glance — fewer top-level items grouped into clear daily hubs (`Dashboard`, `Customers & Visits`, `Properties`, `Quotations`, `Work & Dates`, `Team & Jobs`, `Payments`, `Messages`, `Settings`), in-page top tabs for sub-workflows (`Leads`, `Follow-ups`, `Calls`, `Site Visits`, `Work Changes`, `Photos`, `Reviews`, `Reports`), compact 1-row footer, and crisp Swiss Orange / Obsidian Pro active states.

**Plans:**
- [x] Plan 2.1: Decluttered Sidebar Chrome & Swiss Orange Styling (wave 1)
- [x] Plan 2.2: Flat Plain-Language Sidebar Menu by Role (wave 1)
- [x] Plan 2.3: In-Page Workspace Tab Bars for Secondary Screens (wave 2)

### Phase 3: Simple 3-Step Room Measurement Workflow (`/properties/:id/measurements`)
**Status:** ✅ Complete
**Objective:** Turn `MeasurementCalculator.jsx` into an intuitive on-site measuring flow — 3-step progress bar, 1-tap room creation presets, unified 1-tap surface buttons across desktop and mobile, 1-click door/window deduction shortcut from every surface card, clean empty states, and Swiss Orange / Obsidian Pro styling while preserving all server-side calculation & offline sync guarantees.

**Plans:**
- [x] Plan 3.1: Guided 3-Step Flow & 1-Tap Room Creation (wave 1)
- [x] Plan 3.2: Unified 1-Tap Surface & Opening Deduction Flow (wave 1)
- [x] Plan 3.3: Swiss Orange Styling, Plain Copy & Room Measurement Tests (wave 2)

### Phase 4: Compact Mobile Measurement Rows & Deduction Sheet
**Status:** ✅ Complete
**Objective:** Eliminate repeated `Length (ft)` / `Height / Width (ft)` / `Count` labels inside each surface card, fix 2-line label wrapping alignment on `375px` phones, auto-carry Height when adding walls, and redesign `DeductionDialog` (`Window / Door`) so everything fits cleanly on one phone screen without scrolling.

**Plans:**
- [x] Plan 4.1: Aligned Single-Header Compact Surface Sheet (wave 1)
- [x] Plan 4.2: Shared Wall Height & Compact Single-Screen Deduction Sheet (wave 1)

### Phase 5: Worker-Friendly Two-Mode Quotations (With & Without Measurements)
**Status:** ✅ Complete
**Objective:** Make `/quotations` and `/quotations/new` effortless for blue-collar contractors & labours by clearly presenting the two quotation types (**1. With Room Measurements** vs **2. Without Measurements / Direct Price**), auto-carrying measured room/surface sq.ft cleanly from `/properties/:id/measurements` with 1-tap paint/rate shortcuts, and removing accounting/system jargon (`Area Calculation`, `Lump Sum Quotation`, `MOU`, `Lumpsum Surface Category`) across Web and Mobile.

**Plans:**
- [x] Plan 5.1: Clear 2-Variety Quotation Chooser & Plain Step 0 Flow (wave 1)
- [x] Plan 5.2: Seamless Measurement-to-Quote Carryover & 1-Tap Paint Assignment (wave 2)
- [x] Plan 5.3: Simple Without-Measurements Flow & Regression Verification (wave 2)

### Phase 6: Clean & Simple Direct Quote Flow (`/quotations/new-manual`)
**Status:** ✅ Complete
**Objective:** Remove all visual clutter, competing action headers, legacy purple/teal color clashes, and repetitive `"MOU"` / `"Not specified"` noise from `/quotations/new-manual` (`SingleLineServiceQuickAdd`, `QuotationWorkItemSummary`, `MobileRateDialog`, and `QuotationBuilder`) so contractors/labours can add fixed room/job prices cleanly on web and mobile.

**Plans:**
- [x] Plan 6.1: Simplified Swiss-Themed `SingleLineServiceQuickAdd` Bar (wave 1)
- [x] Plan 6.2: Clean `QuotationWorkItemSummary` Rows with Inline Edit/Delete & Zero Jargon (wave 1)
- [x] Plan 6.3: Compact `/quotations/new-manual` Step 0, Collapsible Optional Details in `MobileRateDialog` & Verification (wave 2)

### Phase 7: Quick-Add Brand Selection & Clean Step 3 Pricing
**Status:** ✅ Complete
**Objective:** Let contractors choose Paint Brand directly inside the `Add Work or Room Price` bar (`SingleLineServiceQuickAdd`) and strip the 8 extra paperwork fields (`Valid until`, `Notes for customer`, `Prepared by`, `Inspected by`, `Estimated Days of Work`, `Product details`, `Terms and conditions`, `Show product key features`) from `QuotationBuilder` Step 3 so pricing & sending is fast and clutter-free.

**Plans:**
- [x] Plan 7.1: Add Brand Dropdown to `SingleLineServiceQuickAdd` & Responsive Grid (wave 1)
- [x] Plan 7.2: Strip Extra Paperwork Inputs from `QuotationBuilder` Step 3 & Verify (wave 1)

### Phase 8: Edit Item Popup & Mobile Work Card Alignment
**Status:** ✅ Complete
**Objective:** Fix every visual misalignment inside the `Edit Item` dialog (`MobileRateDialog` in `QuotationBuilder.jsx` and `quotation-line-item-popup.css`) AND fix the mobile `1. I-n-t-e-r-i-o-r` card stacking bug in `QuotationWorkItemSummary` + mobile tabs/presets in `SingleLineServiceQuickAdd`.

**Plans:**
- [x] Plan 8.1: Fix `MobileRateDialog`, Mobile Work Card Grid Bug & Mobile Quick-Add Layout + Verify (wave 1)

### Phase 9: Fixed Sq.ft Unit & All Mobile Popup Alignment
**Status:** ✅ Complete
**Objective:** Lock `Sq.ft` (`Sq ft`) as the fixed unit across all quotation builders, quick-add bars, pricing tables, and line-item popups, and fix every mobile popup alignment and responsive overflow issue across the app.

**Plans:**
- [x] Plan 9.1: Lock `Sq.ft` Unit & Fix Mobile Alignment Across All Popups (wave 1)

### Phase 10: Mobile Quotation Preview Redesign & Alignment
**Status:** ✅ Complete
**Objective:** Redesign the mobile view of `QuotationPreviewDialog` and read-only `QuotationDocumentItems` cards so each line item shows a compact, easy-to-scan Swiss Slate + Orange card instead of a tall 6-row `<dl>` dump, make the preview edge-to-edge on mobile, and align all preview banners/totals with the Swiss Slate + Orange palette.

**Plans:**
- [x] Plan 10.1: Compact Mobile Line Cards & Edge-to-Edge Quotation Preview (wave 1)

### Phase 11: Guided 3-Step Quotation Flow (Customer & Property → Measurements → Simple Quote Calculator)
**Status:** 🔄 In Progress (Plan 11.1 Task 3 edited & awaiting commit; Plans 11.2–11.3 pending)
**Objective:** Keep `Customer & Property`, `Room Measurements`, and `Quote Calculator` as separate pages connected by one-click jumps in a crystal-clear 3-step journey: minimal inline Customer & Property entry (`Mobile`, `Name`, `Property name`, `Address` first; optional details collapsed), unified step bar with **`Calculate Quotation →`** jump (`?step=1`), and simple auto-filled room/surface rate rows backed by standard `groupAssignments` (zero backend schema changes), while keeping Direct Price & Fast 1-Screen Pad as smaller secondary links.

**Plans:**
- [ ] Plan 11.1: Step 1 — Minimal Customer & Property Setup + One-Click Jump to Measurements (wave 1)
- [ ] Plan 11.2: Step 2 — Unified 3-Step Bar & One-Click Jump from Measurements to Quote (wave 1)
- [ ] Plan 11.3: Step 3 — Simple Auto-Filled Rate Rows Quote Calculator & `?step=1` Auto-Landing (wave 2)

### Phase 12: HomeRefix CRM Hub & Property Management Inspection Dashboard
**Status:** ✅ Complete *(Wave 1 committed at `32f79f7`; Wave 2–3 uncommitted awaiting user approval)*
**Objective:** Import HomeRefix website data safely into Bharath App's hardened `client_hub` CRM backend (`1c36119`), ship the **Connected Sites** CRM Control Center UI (`/connected-sites/:slug`), launch the **Property Management Inspection & Data Handling Dashboard** (`/property-management` + `PropertyDetail` Inspection Dossier + CSV export + printable handover report), and promote both Bharath Apps and HomeRefix through a public showcase page (`/property-management-platform`).

**Plans:**
- [x] Plan 12.1: HomeRefix Workspace Provisioning & Safe Data Import Pipeline (wave 1)
- [x] Plan 12.2: Property Management Inspection & Data Summary Backend API (wave 1)
- [x] Plan 12.3: Connected Brand CRM Hub UI — HomeRefix Control Center (wave 2)
- [x] Plan 12.4: Property Management Inspection & Data Handling Dashboard UI (wave 2)
- [x] Plan 12.5: Printable Inspection Report, Public Promo Page & End-to-End Verification (wave 3)
