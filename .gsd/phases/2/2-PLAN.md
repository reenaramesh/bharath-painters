---
phase: 2
plan: 2
wave: 1
---

# Plan 2.2: Flat Plain-Language Sidebar Menu by Role

## Objective
Eliminate the confusing 27-item accordion sidebar and give Contractors, Customers, and Painters a flat, crystal-clear daily menu (<=9 top-level items) where every deep route highlights its parent hub automatically.

## Context
- `frontend/src/config/navigation.js`
- `frontend/src/utils/hiringNavigation.js`
- `frontend/src/components/Sidebar.jsx`
- `frontend/src/config/navigation.test.mjs`
- `frontend/src/utils/hiringNavigation.test.mjs`

## Tasks

<task type="auto">
  <name>Streamline role navigation entries into 6-9 primary hubs with route aliases</name>
  <files>frontend/src/config/navigation.js, frontend/src/utils/hiringNavigation.js</files>
  <action>
    - Keep `visibleNavigation()` and `App.jsx` route declarations backward-compatible so every permission check (`menuEnabled`, `menuRouteEnabled`) and direct URL still works.
    - Introduce a sidebar hub grouping layer (`sidebarNavigation(entries, role)` or flat clean groups in `Sidebar.jsx`) that shows:
      - **Contractor (9 items)**: `Dashboard`, `Customers & Visits` (aliases: `/opportunities`, `/tasks`, `/site-visits`, `/call-inbox`), `Properties` (aliases: `/measurement-trial`), `Quotations`, `Work & Dates` (`/work-schedules` + `/work-reschedules`, `/work-changes`, `/completed-work`, `/work-photos`, `/work-reviews`), `Team & Jobs` (`/in-house-applicators` + `/jobs`, `/labour-feed`, `/subcontract-work-orders`, `/contractor-network`, `/completed-projects`), `Payments` (`/invoices` + `/contractor-revenue`), `Messages` (`/messages` + `/service-requests`, `/support-tickets`), `Settings` (`/settings` + `/master-services`, `/reports`, `/my-packages`, `/colors-shades`, `/activity-log`).
      - **Customer (6 items)**: `Home`, `My Properties` (alias `/measurement-access`), `Quotations`, `Work Progress` (aliases `/work-changes`, `/completed-work`, `/work-photos`), `Payments`, `Messages & Help` (aliases `/service-requests`, `/customer/connections`, `/customer-reviews`, `/support-tickets`, `/appearance`).
      - **Painter (5-6 items)**: `Home`, `My Work` (`/painter-assignments` + `/opportunities`, `/job-activity?section=HISTORY`, `/in-house-applicators`), `Find Jobs` (freelance only), `Labour Feed`, `My Earnings`, `Messages` (`/messages` + `/work-photos`, `/work-reviews`, `/support-tickets`, `/settings`).
    - Sum pending notification badges onto the parent hub item so no unread alerts are hidden.
    - Render `Admin` and `Support` roles with clean flat/two-group sections without losing any admin link.
  </action>
  <verify>cd frontend; node --test src/config/navigation.test.mjs src/utils/hiringNavigation.test.mjs</verify>
  <done>Contractors see <=9 plain-English top-level links without scrolling; navigating to any child page highlights its parent hub in orange.</done>
</task>

<task type="auto">
  <name>Update navigation unit tests to enforce the simplified hub guarantees</name>
  <files>frontend/src/config/navigation.test.mjs, frontend/src/utils/hiringNavigation.test.mjs</files>
  <action>
    - Update unit tests to verify every role's simplified hub count (`CONTRACTOR <= 9`, `CUSTOMER <= 6`, `PAINTER <= 6`), ensure all `route` and `alias` targets map to declared React routes in `App.jsx`, verify disabled sections remain excluded by `menuEnabled`, and verify parent hubs highlight when visiting child URLs like `/site-visits`, `/contractor-revenue`, `/labour-feed`, `/service-requests`.
  </action>
  <verify>cd frontend; node --test src/config/navigation.test.mjs src/utils/hiringNavigation.test.mjs</verify>
  <done>All navigation and hiring consolidation unit tests pass with 0 failures.</done>
</task>

## Success Criteria
- [ ] Contractor left menu displays 9 simple items with no accordion clutter.
- [ ] Customer left menu displays 6 simple items; Painter displays 5-6 items.
- [ ] Every existing URL and permission rule continues working.
