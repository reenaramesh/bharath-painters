---
phase: 12
plan: 4
wave: 2
depends_on:
  - 12.2
gap_closure: false
---

# Plan 12.4: Property Management Inspection & Data Handling Dashboard UI

## Objective
Turn Bharath App's Property Management capabilities into a polished, high-trust **Inspection & Data Handling Dashboard** (`/property-management` + unified **Inspection Dossier** section inside `PropertyDetail`) backed entirely by Plan 12.2's live aggregation API, making Bharath App immediately showcase-ready for property managers, landlords, and HomeRefix property operations.

## Context
Load these files for context:
- `.gsd/SPEC.md`
- `backend/quotations/property_dashboard_views.py` (created in Plan 12.2)
- `frontend/src/pages/PropertyDetail.jsx`
- `frontend/src/pages/Properties.jsx`
- `frontend/src/pages/SiteVisits.jsx`
- `frontend/src/pages/SiteVisitInspection.jsx`
- `frontend/src/App.jsx`
- `frontend/src/config/navigation.js`
- `frontend/src/config/routePresentation.js`
- `frontend/src/components/WorkspaceHubTabs.jsx`

## Tasks

<task type="auto">
  <name>Create property management formatting helpers and unit tests</name>
  <files>
    frontend/src/utils/propertyManagementFormat.js
    frontend/src/utils/propertyManagementFormat.test.mjs
  </files>
  <action>
    Create `frontend/src/utils/propertyManagementFormat.js`:
    - `formatINR(value)` — clean `₹` formatting with `0` or `2` decimals handling `null`/`undefined`/non-numeric strings safely.
    - `severityMeta(severity)` — plain visitor/operator label + Swiss badge classes for `ROUTINE` (`Routine`), `URGENT` (`Urgent`), `SAFETY` (`Safety Risk`).
    - `responsibilityMeta(paidBy)` — label + badge classes for `OWNER` (`Owner`), `TENANT` (`Tenant`), `SHARED` (`50/50 Split`).
    - `percentageOf(part, total)` — safe integer `0..100` percentage handling `total <= 0` without `NaN` or `Infinity`.
    - `buildDashboardQuery({ q, severity, paid_by, trade, date_from, date_to, exportCsv })` — strips empty filters and appends `export=csv` cleanly.
    - Create `frontend/src/utils/propertyManagementFormat.test.mjs` (`node:test`) covering zero/negative totals, invalid numbers, all severity/paid_by mappings, and query serialization with/without `exportCsv`.

    AVOID: Displaying `NaN`, `₹0.00` glitches, or internal enum strings (`SAFETY_RISK`, `PAID_BY_OWNER`) directly in UI.
    USE: Pure functions shared by `PropertyManagementDashboard.jsx` and `PropertyDetail.jsx`.
  </action>
  <verify>Set-Location frontend; node --test src/utils/propertyManagementFormat.test.mjs</verify>
  <done>All helper tests pass including zero-division, malformed value, and filter query edge cases.</done>
</task>

<task type="auto">
  <name>Build PropertyManagementDashboard page (/property-management)</name>
  <files>
    frontend/src/pages/PropertyManagementDashboard.jsx
  </files>
  <action>
    Create `frontend/src/pages/PropertyManagementDashboard.jsx` with Swiss Slate + Orange (`#EA580C`) & Obsidian Pro aesthetic (clean visual hierarchy, calm scannable blocks, zero fake data, zero internal jargon):
    - **Header**: `"Property Management"` / `"Inspection & Data Hub"`, concise visitor/manager-friendly description, and 3 clear actions: **Schedule Inspection** (`/site-visits`), **Add Property** (`/properties?action=add`), **Export CSV** (downloads real blob from `/api/quotations/property-management/dashboard/?export=csv` using active filters, revoking object URL after click).
    - **Top KPI Strip** (responsive `grid-cols-2 lg:grid-cols-5`):
      - Managed Properties (`inspected_properties` / `total_properties`)
      - Open Findings (`urgent_findings` urgent · `safety_findings` safety)
      - Evidence Photos (`evidence_photos`)
      - Estimated Total (`Owner` vs `Tenant` split summary)
      - Inspection Quotes (`quotes_from_inspections`)
    - **Visual Data Breakdowns** (2 clean cards):
      - **Issues by Trade**: horizontal proportional progress bars across Painting, Plumbing, Electrical, Carpentry, Cleaning, Waterproofing & Civil, Basic Repair with count + estimated INR.
      - **Cost Responsibility Split**: clean visual split bar comparing **Owner**, **Tenant**, and **50/50 Split** shares & totals.
    - **Filterable Inspection Findings & Data Register**:
      - Search input, Severity dropdown, Responsibility dropdown, Trade dropdown, Date range (`from`/`to`), and Clear filters button (`>= 44px`, `16px` font on mobile).
      - Desktop table / `375px` mobile stacked cards showing Property & Customer, Area & Issue Description, Trade, Severity badge, Photo count badge, Responsibility badge, Estimated Amount, and 1-click links: **Inspect** (`/site-visits/:id/inspect`), **Property** (`/properties/:id`), and **Quote** (`/quotations/:id` when linked).
    - **Recent Inspected Sites** compact strip linking directly to each visit inspection & printable report (`/site-visits/:id/report`, added in Plan 12.5 — render conditionally or link straight to `/site-visits/:id/inspect` until Plan 12.5 adds `/report`).
    - Handle loading, error-with-retry, and friendly empty state (`No inspection records yet — schedule a site visit to start logging findings and photos.`).

    AVOID: Putting raw API enum names, "demo", or owner reassurance notes in UI copy (`<RULE[user_global]>`).
    USE: Real live data from `/api/quotations/property-management/dashboard/`.
  </action>
  <verify>npm.cmd --prefix frontend run lint; npm.cmd --prefix frontend run typecheck</verify>
  <done>`PropertyManagementDashboard.jsx` passes lint and typecheck, supports CSV export with current filters, and renders clean responsive layouts at `375px` and desktop.</done>
</task>

<task type="auto">
  <name>Add Inspection Dossier to PropertyDetail and wire navigation routes</name>
  <files>
    frontend/src/pages/PropertyDetail.jsx
    frontend/src/App.jsx
    frontend/src/config/navigation.js
    frontend/src/config/routePresentation.js
    frontend/src/components/WorkspaceHubTabs.jsx
  </files>
  <action>
    - In `frontend/src/pages/PropertyDetail.jsx`, fetch `/api/quotations/properties/${id}/inspection-summary/` alongside existing `loadPropertyDetail` (gracefully catching failures without blocking property measurements!) and render a compact **Inspection History & Evidence** `SectionCard`:
      - Summary pills (visits count, urgent/safety count, photo count, Owner / Tenant / 50-50 estimated split).
      - Recent visit list with date, status, finding count, thumbnail preview grid of attached inspection photos (clicking opens image or navigates to `/site-visits/:visitId/inspect`), and links to generated quotations.
      - Primary CTA: **Schedule Inspection** (`/site-visits?customer=${property.customer}&property=${property.id}`) + link to **Open Inspection Dashboard** (`/property-management`).
    - Wire `/property-management` in `frontend/src/App.jsx` (under `ProtectedRoute` + `DashboardLayout` with `VerifiedContractorRoute`? Allow `CONTRACTOR` and `ADMIN` — gate cleanly inside component or role check so Admin can access too!).
    - Add `"Property Dashboard"` tab link in `WorkspaceHubTabs.jsx` (create `properties` contractor entries or add inside `properties` hub alongside `Properties & Rooms` — keep Contractor sidebar **<= 9 flat hubs**!).
    - Add `/property-management` in `navigation.js` and `routePresentation.js` (`'properties'`, `'Property Management'`).

    AVOID: Breaking existing `PropertyDetail` measurement/edit/share actions or adding a 10th Contractor sidebar link.
    USE: Existing `properties` hub tab bar and graceful independent loading of `inspection-summary/`.
  </action>
  <verify>Set-Location frontend; node --test src/utils/propertyManagementFormat.test.mjs; npm.cmd run lint; npm.cmd run typecheck; $env:VITE_API_URL='https://api.example.com/api'; npm.cmd run build</verify>
  <done>`PropertyManagementDashboard` and `PropertyDetail` Inspection Dossier compile cleanly, sidebar stays <= 9 hubs, and tests/lint/typecheck/build pass.</done>
</task>

## Must-Haves
After all tasks complete, verify:
- [ ] `/property-management` displays live KPIs, trade/responsibility breakdowns, filterable findings register, and working CSV download.
- [ ] `PropertyDetail` displays Inspection History & Evidence without disrupting measurement workflows.
- [ ] Zero fake/placeholder stats or forbidden internal copy in UI.

## Success Criteria
- [ ] `propertyManagementFormat.test.mjs`, `lint`, `typecheck`, and `vite build` all pass.
- [ ] Existing `PropertyDetail` tests (`propertyDetailLoad.test.mjs`) still pass.
