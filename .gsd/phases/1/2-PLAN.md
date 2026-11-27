---
phase: 1
plan: 2
wave: 1
gap_closure: false
---

# Plan 1.2: Calm 3-Block Home Dashboards

## Objective
Declutter `ContractorDashboard.jsx` and `CustomerDashboard.jsx` so users immediately understand what needs their attention today in 3 seconds, instead of scrolling past giant hero illustrations, 10 stacked panels, and dense directories.

## Context
- `.gsd/SPEC.md`
- `frontend/src/pages/ContractorDashboard.jsx`
- `frontend/src/pages/CustomerDashboard.jsx`
- `frontend/src/components/DashboardWelcomeBanner.jsx`
- `frontend/src/pages/contractor-dashboard.css`

## Tasks

<task type="auto">
  <name>Redesign ContractorDashboard into a calm 3-block Home screen</name>
  <files>
    frontend/src/pages/ContractorDashboard.jsx
    frontend/src/pages/contractor-dashboard.css
  </files>
  <action>
    1. Replace the oversized 1024px decorative hero image + dense stacked layout with a clean 3-block hierarchy:
       - **Block 1 (Compact Header)**: Friendly greeting ("Namaste, ...") + 1 clear Primary CTA (`+ New Quote`) + 2 quick pills (`+ Add Client`, `Schedule Visit`) + Refresh.
       - **Block 2 (Today's Action List)**: Combine Pending Attendance Approvals, Today's Site Visits, and Overdue Follow-ups into one clear **"Needs Your Attention Today"** card with 1-click links/actions.
       - **Block 3 (4 Key Numbers + Recent Activity)**: 4 scannable metric tiles (Clients, Active Sites, Open Quotes, Payments Collected) + a clean 2-column Recent Quotes & Recent Clients summary.
    2. Move the heavy `Monthly Revenue Chart`, `Customer Pipeline`, `ContractorWorkspaceFeed`, and `7-column Service Directory` into a collapsible **"More Insights & Service Directory"** toggle (collapsed by default) so the default home screen stays calm and fast to scan on both desktop and mobile.
  </action>
  <verify>
    cd frontend && npm.cmd run lint && npm.cmd run typecheck
  </verify>
  <done>
    ContractorDashboard opens with 3 clean sections above the fold, zero giant overlapping artwork on mobile, and an expandable insights drawer for charts/directory.
  </done>
</task>

<task type="auto">
  <name>Streamline CustomerDashboard with clear "Next Step" cards</name>
  <files>
    frontend/src/pages/CustomerDashboard.jsx
    frontend/src/pages/customer-dashboard.css
  </files>
  <action>
    1. Replace the decorative `DashboardWelcomeBanner` artwork clutter on `CustomerDashboard` with a clean welcome header showing the homeowner's active project summary and 1 primary action ("Request a Quote" or "Review Pending Quote").
    2. Surface **"Needs Your Response"** prominently at the top for: pending contractor connection requests, quotations awaiting approval, upcoming site visits, and completed work awaiting customer sign-off.
    3. Keep all existing data fetches and error/retry states intact.
  </action>
  <verify>
    cd frontend && $env:VITE_API_URL="https://bharath-painters-api.onrender.com/api" && npm.cmd run build
  </verify>
  <done>
    CustomerDashboard highlights pending approvals, visits, and sign-offs first in plain English and builds cleanly.
  </done>
</task>

## Must-Haves
- [ ] Contractor and Customer Home screens show only 3 scannable blocks by default.
- [ ] All existing metrics, charts, and directory links remain accessible (not deleted).

## Success Criteria
- [ ] `npm run lint`, `npm run typecheck`, and `npm run build` succeed in `frontend/`.
