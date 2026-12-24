---
phase: 12
plan: 5
wave: 3
depends_on:
  - 12.3
  - 12.4
gap_closure: false
---

# Plan 12.5: Printable Inspection Report, Public Promo Page & End-to-End Verification

## Objective
Complete the promotional loop connecting **Bharath App** (as a Property Management Inspection & Data Handling Dashboard) and **HomeRefix**: ship a clean printable/PDF inspection handover report that owners and tenants can share, publish a visitor-facing Property Management showcase page (`/property-management-platform`) with HomeRefix cross-promotion and tracked enquiry routing, and run end-to-end verification across both desktop and `375px` mobile viewports.

## Context
Load these files for context:
- `.gsd/SPEC.md`
- `frontend/src/App.jsx`
- `frontend/src/config/routePresentation.js`
- `frontend/src/pages/SiteVisitInspection.jsx`
- `frontend/src/pages/PropertyManagementDashboard.jsx`
- `frontend/src/pages/PublicContractorProfile.jsx`
- `frontend/src/utils/propertyManagementFormat.js`
- `<RULE[user_global]>` (strict public copy guardrail: audience is always end visitors/property managers/homeowners; zero internal/owner/dev/workflow words)

## Tasks

<task type="auto">
  <name>Build printable Property Inspection Handover Report (/site-visits/:id/report)</name>
  <files>
    frontend/src/pages/SiteVisitInspectionReport.jsx
    frontend/src/pages/SiteVisitInspection.jsx
    frontend/src/pages/PropertyManagementDashboard.jsx
    frontend/src/App.jsx
  </files>
  <action>
    Create `frontend/src/pages/SiteVisitInspectionReport.jsx` (`/site-visits/:id/report` inside `ProtectedRoute`):
    - Fetches `/quotations/site-visits/${id}/` and renders a crisp, print-optimized (`@media print` hiding sidebar/buttons, clean A4 page breaks, zero clipped photos) handover report:
      - Header with contractor/workspace name, `"Property Inspection Report"`, visit reference, inspection date, property address, and customer name.
      - Executive summary strip: total findings, Urgent / Safety Risk counts, Photo evidence count, and **Owner / Tenant / 50-50 Split** estimated totals (`Decimal`-safe string sums).
      - Room/area-grouped findings with trade badge, severity badge, description, qty/unit/rate, responsibility tag, notes, and embedded evidence photos (lazy off during print so all photos render).
      - Sign-off footer lines (`Inspected by`, `Property Owner / Manager`, `Date`) + subtle `"Powered by Bharath Apps · Property Inspection & Data Platform"` footer branding (only plain customer-facing branding, zero internal tags).
      - Action toolbar (hidden on print): **Print / Save PDF** (`window.print()`), **Back to Inspection** (`/site-visits/:id/inspect`), **Open Property Dashboard** (`/property-management`).
    - Add **Inspection Report** link button in `SiteVisitInspection.jsx` header and in `PropertyManagementDashboard.jsx`'s Recent Inspected Sites strip.
    - Register `/site-visits/:id/report` in `frontend/src/App.jsx`.

    AVOID: Hardcoding HomeRefix branding onto unrelated contractors' reports; only show the contractor's own profile/company name plus the subtle platform footer.
    USE: Existing `propertyManagementFormat.js` helpers and clean `@media print` CSS.
  </action>
  <verify>npm.cmd --prefix frontend run lint; npm.cmd --prefix frontend run typecheck</verify>
  <done>`/site-visits/:id/report` loads live inspection items and photos, prints cleanly to A4 PDF via browser print dialog without nav chrome, and links cleanly from both `SiteVisitInspection` and `PropertyManagementDashboard`.</done>
</task>

<task type="auto">
  <name>Create public Property Management Platform & HomeRefix promo page</name>
  <files>
    frontend/src/pages/PropertyManagementPromo.jsx
    frontend/src/App.jsx
    frontend/src/config/routePresentation.js
  </files>
  <action>
    Create `frontend/src/pages/PropertyManagementPromo.jsx` registered as a **public** route `/property-management-platform` in `App.jsx` (outside `ProtectedRoute` and `DashboardLayout`) and marked `publicPage = true` in `routePresentation.js`:
    - Write 100% visitor-facing copy obeying `<RULE[user_global]>` (NO "demo", "option", "GMB", "real asset", "migrated", pixel specs, or developer jargon — speak directly to property managers, landlords, gated-community owners, and facility teams):
      1. **Hero**: Position Bharath Apps clearly as a **Property Inspection & Data Handling Dashboard** — structured room-by-room inspections, photo-backed issue tracking, Owner vs Tenant cost attribution, instant multi-trade quotes, and downloadable CSV/PDF handover reports. Primary CTA: **Get Started Free** (`/register?source=property_management`); secondary CTA: **Sign In** (`/login`).
      2. **Visual Dashboard Walkthrough**: Clean Swiss Slate + Orange preview card illustrating the 4 pillars (**Multi-Trade Inspection Capture**, **Photo Evidence & Severity Tags**, **Owner / Tenant Cost Split**, **Centralized Reports & Data Export**) using crisp Lucide icons & structured HTML (no misleading live-metric claims or fake customer reviews!).
      3. **Supported Trades & Workflows**: Painting, Deep Cleaning, Plumbing, Electrical, Carpentry, Waterproofing & Civil, Basic Repairs — from site visit -> inspection -> room measurement -> quote -> completion handover.
      4. **HomeRefix Partner Spotlight**: Clear co-promotion card introducing **HomeRefix** (home painting, repairs, and rental property readiness powered by Bharath Apps' inspection and CRM workflow), linking outward cleanly (`https://homerefix.in` with `rel="noopener noreferrer"` and UTM params `utm_source=bharathapps&utm_medium=referral&utm_campaign=property_management`) + plain CTA back to `/register?source=homerefix_partner`.
      5. **FAQ & Footer**: Short practical Q&A (who it's for, mobile site use, photo evidence, CSV/PDF reports, multi-property handling) and clean links (`/register`, `/login`, `/contractor-profile`).
    - Ensure responsive layout from `375px` mobile through `1440px` desktop, `>= 44px` button targets, and semantic `<title>` / meta description update on mount (restoring previous title on unmount).

    AVOID: Inventing fake testimonials, fake customer counts, fake savings percentages, or any internal/owner-reassurance language.
    USE: Concrete real product capabilities actually built in Bharath Apps.
  </action>
  <verify>Select-String -Path frontend/src/pages/PropertyManagementPromo.jsx -Pattern 'GMB|Real asset|Option 1|Not a placeholder|Migrated|For review|Demo' -CaseSensitive:$false; npm.cmd --prefix frontend run lint; npm.cmd --prefix frontend run typecheck</verify>
  <done>`/property-management-platform` renders publicly with zero auth gate, zero forbidden internal copy, HomeRefix co-promotion link with UTM tags, and passes lint/typecheck.</done>
</task>

<task type="auto">
  <name>Run full regression suite and build verification</name>
  <files>
    .gsd/phases/12/VERIFICATION.md
  </files>
  <action>
    Run end-to-end verification across backend and frontend, and record exact outputs in `.gsd/phases/12/VERIFICATION.md`:
    - Backend: `client_hub` + `quotations.test_property_dashboard` + `makemigrations --check --dry-run` + `manage.py check`.
    - Frontend: `clientHubApi.test.mjs`, `propertyManagementFormat.test.mjs`, `propertyDetailLoad.test.mjs`, `oxlint`, `typecheck`, and production `vite build` (`VITE_API_URL=https://api.example.com/api`).
    - Document any manual browser verification items (real print preview of `/site-visits/:id/report`, `375px` responsive screenshot check of `/connected-sites`, `/property-management`, and `/property-management-platform`, and live HomeRefix export confirmation).
  </action>
  <verify>Set-Location frontend; node --test src/utils/clientHubApi.test.mjs src/utils/propertyManagementFormat.test.mjs src/utils/propertyDetailLoad.test.mjs; npm.cmd run lint; npm.cmd run typecheck; $env:VITE_API_URL='https://api.example.com/api'; npm.cmd run build</verify>
  <done>All automated backend and frontend tests, lint, typecheck, and production build pass, and `VERIFICATION.md` records concrete results plus final operator checklist.</done>
</task>

## Must-Haves
After all tasks complete, verify:
- [ ] Printable inspection report (`/site-visits/:id/report`) hides app chrome on print and shows photo evidence + Owner/Tenant splits.
- [ ] Public promo page (`/property-management-platform`) obeys `<RULE[user_global]>`, promotes Bharath Apps as a Property Management Inspection & Data Handling Dashboard, and co-promotes HomeRefix with UTM-tagged links.
- [ ] All automated tests, lint, typecheck, and build succeed.

## Success Criteria
- [ ] Backend tests (`client_hub`, `quotations.test_property_dashboard`), frontend unit tests, `oxlint`, `typecheck`, and `vite build` all pass.
- [ ] No fake metrics, testimonials, or internal copy anywhere on public pages.
