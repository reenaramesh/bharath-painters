---
phase: 1
plan: 1
wave: 1
gap_closure: false
---

# Plan 1.1: Plain-Language Navigation Consolidation & Bug Fix

## Objective
Eliminate sidebar overwhelm (currently 16 groups and 35+ links for contractors) by organizing navigation into 6 clear, friendly task hubs, fixing the nested array bug on `labour-feed` (`[C, E]` → `[...C, ...E]`), and preserving every existing React route and permission rule.

## Context
- `.gsd/SPEC.md`
- `frontend/src/config/navigation.js`
- `frontend/src/config/navigation.test.mjs`
- `frontend/src/components/Sidebar.jsx`
- `frontend/src/App.jsx`

## Tasks

<task type="auto">
  <name>Consolidate sidebar groups and fix labour-feed role visibility</name>
  <files>
    frontend/src/config/navigation.js
    frontend/src/config/navigation.test.mjs
  </files>
  <action>
    1. Fix `labour-feed` roles from `[C, E]` to `[...C, ...E]` so both Contractors and Painters actually see the Labour Hub link.
    2. Consolidate `GROUPS` into 6 clear, everyday sections for Contractors/Customers/Painters while retaining Admin/Support sections:
       - `Home` (Dashboard)
       - `Clients & Visits` (Customers, Leads, Follow-ups, Site Visits, Call Inbox)
       - `Quotes & Money` (Properties & Measurements, Quotations, Invoices, Payments)
       - `Site Work & Team` (Work Schedules, Work Photos, My Staff & Attendance, Partner Work Orders)
       - `Labour & Jobs` (Labour Feed, Job Postings, Bookings & Requests, Contacts)
       - `Messages & Help` (Messages, Service Requests, Support)
       - `Settings` (Settings, Services & Rates, Reports, Subscription)
    3. Rename technical labels to plain, friendly wording (e.g., `Employees & Attendance` -> `My Staff & Attendance`, `Subcontract Work Orders` -> `Partner Work Orders`, `Area Calculation` -> `Measurements`).
    4. Collapse secondary/rare groups (`Settings`, `Business Setup`) by default in `Sidebar.jsx` when no saved group preference exists, so the sidebar fits comfortably without scrolling.
    5. Update `frontend/src/config/navigation.test.mjs` to verify the simplified groups while keeping all route-declaration and role-separation invariants intact.
  </action>
  <verify>
    node --test frontend/src/config/navigation.test.mjs
  </verify>
  <done>
    All navigation tests pass; `visibleNavigation('CONTRACTOR')` renders <= 7 clear groups; `labour-feed` is present for both `CONTRACTOR` and `PAINTER`.
  </done>
</task>

<task type="auto">
  <name>Remove redundant chrome on mobile and top-level pages</name>
  <files>
    frontend/src/layouts/DashboardLayout.jsx
    frontend/src/components/FloatingQuickActions.jsx
    frontend/src/components/premium/WorkspaceBreadcrumbs.jsx
  </files>
  <action>
    1. Hide `FloatingQuickActions` on mobile viewports (`md:block hidden` or only show when `MobileBottomNav` is absent) so two floating/bottom nav bars never stack on phones.
    2. Hide `WorkspaceBreadcrumbs` on top-level overview routes (`/dashboard`, `/customer-dashboard`, `/labour-feed`) so pages open cleanly without redundant "Home / Dashboard" text.
    3. Keep all keyboard focus, escape handling, and role checks unchanged.
  </action>
  <verify>
    cd frontend && npm.cmd run lint && node --test src/components/FloatingQuickActions.test.mjs
  </verify>
  <done>
    Mobile screens show a single clean bottom navigation bar without overlapping floating `+` buttons, and top-level dashboards open without redundant breadcrumbs.
  </done>
</task>

## Must-Haves
- [ ] Every visible navigation item still maps to a declared `<Route>` in `App.jsx`.
- [ ] `labour-feed` works in sidebar for both Contractors and Painters.
- [ ] No overlapping mobile bottom nav + floating action button.

## Success Criteria
- [ ] `node --test frontend/src/config/navigation.test.mjs` passes.
- [ ] `frontend` lint and typecheck pass with 0 errors.
