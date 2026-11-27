# Phase 3 Navigation & UI Implementation Plan

> **For agentic workers:** This plan is being executed inline in the active Phase 3 task. Keep each change route-preserving and focused.

**Goal:** Simplify role-based navigation across Bharath Apps while preserving every route, permission, workflow and existing premium design foundation.

**Architecture:** Use the existing `NAVIGATION` registry as the single source for sidebar labels, role visibility, active route matching and translations. Reuse existing route-backed workspace navigation on schedule and B2B pages; keep the route components and their business logic independent.

**Tech Stack:** React 19, React Router, Lucide, i18next/transliteration, Node test runner, Vite, Playwright.

---

## Baseline inventory

Navigation files already contain uncommitted Phase 1/2/UI work. They were reviewed in place; no reset, checkout, staging or migration action is part of this plan.

| Role | Destinations and route | Current grouping / overlap | Decision |
|---|---|---|---|
| Contractor | Dashboard `/dashboard`; Customers `/customers`; Leads `/leads`; Call Inbox `/call-inbox`; Site Visits `/site-visits`; Quotations `/quotations`; Properties `/properties`; Tasks `/tasks`; Work schedules `/work-schedules`; reschedule alias `/work-reschedules`; Work changes `/work-changes`; Completed Work `/completed-work`; Work Photos `/work-photos`; Reviews `/work-reviews` | CRM, properties, quotations mixed; follow-ups grouped under work; schedule alias exists but reschedule has a separate component | Separate CRM, properties, quotations and work groups; keep Tasks as an independent follow-up destination; link schedule and reschedule screens in both directions |
| Contractor | Portfolio `/completed-projects`; Employees `/in-house-applicators`; Painters `/painter-contacts`; Jobs `/jobs`; Applications `/job-activity`; Bookings `/applicator-bookings`; Contacts/Referrals `/applicator-team`; Work Orders `/subcontract-work-orders`; Contractor Network `/contractor-network` | Portfolio under setup; employees under hiring; hiring views not linked; B2B already grouped | Move portfolio to its own group; give employee management a distinct group; retain painter contacts separately; preserve B2B page tabs and add consistent hiring navigation |
| Contractor | Invoices `/invoices`; Customer Payments & Revenue `/contractor-revenue`; Settings `/settings`; Theme legacy `/contractor-theme`; account/profile `/profile`, `/account-security` | Accounting records are separate; theme is aliased to existing settings | Keep invoice/payment entries separate; settings remains the profile/business/appearance hub and legacy paths remain supported |
| Painter | Jobs `/jobs`; Applications `/job-activity`; Bookings `/applicator-bookings`; Availability `/applicator-availability`; Assignments `/painter-assignments`; in-house employment `/in-house-applicators`; Earnings `/in-house-earnings`; Messages `/messages`; Settings `/settings` | Finding work and active work are split inconsistently; marketplace views are employment-gated | Group finding-work destinations and active work separately; preserve existing employment filtering and backend record distinction |
| Customer | Properties `/customer-properties`; Quotations `/customer-quotations`; Shared Measurements `/measurement-access`; Schedules `/work-schedules`; Work Changes `/work-changes`; Completed Work `/completed-work`; Payments `/customer-invoices`; Messages `/messages`; Service Requests `/service-requests`; Connections `/customer/connections`; Reviews `/customer-reviews`; profile/security | Properties, schedules and finance are grouped by general module rather than customer tasks | Group customer navigation around properties/measurements, project progress, communication and payments; keep time-sensitive measurement access direct |
| Admin / Support | Contractors `/contractors`; professionals `/painters`; customer connections `/customer-connections`; billing `/billing`; revenue `/revenue`; reports `/reports`; packages `/packages`; catalogue `/master-services`; integrations `/admin-integrations`; support routes `/support-tickets`, `/support-staff`, `/support-workspace` | Present routes remain available in existing role-specific groups | Preserve every destination and permission; improve grouping/labels only |

The application routes are declared in `frontend/src/App.jsx`. Sidebar visibility is role/employment-filtered in `frontend/src/config/navigation.js`, then filtered by contractor menu visibility in `frontend/src/utils/menuVisibility.js`. `navigationResources.js` generates label translations from that registry. The mobile bottom bar is a role-specific shortcut subset; all other destinations remain reachable in the mobile sidebar.

## Planned files

- `frontend/src/config/navigation.js`: role-safe group and label organization without changing route targets or gates.
- `frontend/src/config/navigation.test.mjs` and `frontend/src/utils/painterModule.test.mjs`: assert role groups, key destinations, translation coverage and preserved routes.
- `frontend/src/components/WorkspaceSectionNav.jsx` (if needed): shared route-link navigation for existing related pages.
- `frontend/src/pages/WorkSchedules.jsx`, `WorkReschedules.jsx`, hiring pages, settings and B2B pages: connect only existing routes with accessible contextual navigation.
- `docs/plans/2026-10-17-phase3-navigation-ui.md`: record implementation and verification results.

## Execution and verification

1. Add focused failing navigation assertions before changing group placement.
2. Update the central navigation registry and generated translation coverage.
3. Connect schedule, hiring, employee, B2B and settings pages through route-backed contextual navigation, without changing their APIs or state transitions.
4. Run focused Node navigation tests, frontend lint/build and contract typecheck where applicable.
5. Run isolated browser checks at 360, 390, 430, 490, 768, 1024 and 1440 px; inspect horizontal overflow, active links, keyboard reachability, sidebar and mobile shortcuts.
6. Review scoped diffs and verify that backend files and Phase 2 migrations remain untouched.


## Complete navigation registry inventory

Every destination currently rendered by the central navigation registry is listed below. Role visibility is the registry gate; contractor menu preferences may further hide entries, and pages marked verified also retain their existing contractor verification gate. Direct App routes remain declared and are checked separately, including deep links that are not primary sidebar items.

| ID | Route and compatibility aliases | Roles / employment restriction | Primary group | Additional visibility condition |
|---|---|---|---|---|
| dashboard | `/dashboard`; aliases: /applicator | CONTRACTOR, PAINTER, ADMIN | Overview | role/menu visibility |
| customer-dashboard | `/customer-dashboard` | CUSTOMER | Overview | role/menu visibility |
| customers | `/customers` | CONTRACTOR | Customers & CRM | role/menu visibility |
| leads | `/leads` | CONTRACTOR | Customers & CRM | role/menu visibility |
| opportunities | `/opportunities` | CONTRACTOR | Customers & CRM | role/menu visibility |
| tasks | `/tasks` | CONTRACTOR | Customers & CRM | role/menu visibility; badge: tasks |
| call-inbox | `/call-inbox` | CONTRACTOR | Customers & CRM | role/menu visibility |
| site-visits | `/site-visits` | CONTRACTOR | Customers & CRM | role/menu visibility |
| properties | `/properties`; aliases: /measurement-trial | CONTRACTOR | Properties & Measurements | role/menu visibility |
| customer-properties | `/customer-properties` | CUSTOMER | Properties & Measurements | role/menu visibility |
| measurement-access | `/measurement-access` | CUSTOMER | Properties & Measurements | role/menu visibility; badge: measurement_access |
| quotations | `/quotations` | CONTRACTOR | Quotations | role/menu visibility; verified-contractor page gate |
| customer-quotations | `/customer-quotations` | CUSTOMER | Quotations | role/menu visibility |
| projects | `/completed-projects` | CONTRACTOR | Portfolio / Showcase | role/menu visibility; verified-contractor page gate |
| schedules | `/work-schedules`; aliases: /work-reschedules | CONTRACTOR, CUSTOMER | Work Management | role/menu visibility; badge: work_updates |
| work-changes | `/work-changes` | CONTRACTOR, CUSTOMER | Work Management | role/menu visibility |
| subcontracts | `/subcontract-work-orders` | CONTRACTOR | B2B Subcontracting | role/menu visibility; verified-contractor page gate |
| assignments | `/painter-assignments` | PAINTER | My Work | role/menu visibility |
| availability | `/applicator-availability` | PAINTER; employment: freelance | Find Work | role/menu visibility |
| completed | `/completed-work` | CONTRACTOR, CUSTOMER | Work Management | role/menu visibility |
| photos | `/work-photos` | CONTRACTOR, PAINTER, CUSTOMER, ADMIN | Work Management | role/menu visibility |
| reviews | `/work-reviews` | CONTRACTOR, PAINTER | Work Management | role/menu visibility |
| employees | `/in-house-applicators` | CONTRACTOR | My Employees | role/menu visibility |
| painter-contacts | `/painter-contacts`; aliases: /painters/contacts | CONTRACTOR | Hiring & Network | role/menu visibility |
| employment | `/in-house-applicators` | PAINTER; employment: in-house | My Work | role/menu visibility |
| network | `/contractor-network` | CONTRACTOR | B2B Subcontracting | role/menu visibility; verified-contractor page gate |
| jobs | `/jobs`; aliases: /painter-seeking | CONTRACTOR | Hiring & Network | role/menu visibility |
| available-work | `/jobs`; aliases: /painter-seeking | PAINTER; employment: freelance | Find Work | role/menu visibility |
| job-activity | `/job-activity` | CONTRACTOR | Hiring & Network | role/menu visibility |
| painter-applications | `/job-activity` | PAINTER; employment: freelance | Find Work | role/menu visibility |
| painter-bookings | `/applicator-bookings` | PAINTER; employment: freelance | Find Work | role/menu visibility; badge: applicator_bookings |
| painter-history | `/job-activity?section=HISTORY` | PAINTER | My Work | role/menu visibility |
| referrals | `/applicator-team` | CONTRACTOR | Hiring & Network | role/menu visibility |
| bookings | `/applicator-bookings`; aliases: /find-painter | CONTRACTOR | Hiring & Network | role/menu visibility; badge: applicator_bookings |
| contractors | `/contractors` | ADMIN | People & Network | role/menu visibility |
| professionals | `/painters` | ADMIN | People & Network | role/menu visibility |
| connections-admin | `/customer-connections` | ADMIN | People & Network | role/menu visibility |
| connections | `/customer/connections`; aliases: /customer/connection-requests | CUSTOMER | People & Network | role/menu visibility; badge: connection_requests |
| customer-reviews | `/customer-reviews` | CUSTOMER | People & Network | role/menu visibility |
| invoices | `/invoices` | CONTRACTOR | Finance | role/menu visibility; verified-contractor page gate |
| receipts | `/contractor-revenue` | CONTRACTOR | Finance | role/menu visibility; verified-contractor page gate |
| earnings | `/in-house-earnings` | PAINTER | My Work | role/menu visibility |
| customer-invoices | `/customer-invoices` | CUSTOMER | Finance | role/menu visibility |
| billing | `/billing` | ADMIN | Finance | role/menu visibility |
| revenue | `/revenue` | ADMIN | Finance | role/menu visibility |
| messages | `/messages` | CONTRACTOR, PAINTER, CUSTOMER | Communication | role/menu visibility; badge: messages |
| requests | `/service-requests` | CONTRACTOR, CUSTOMER | Communication | role/menu visibility; badge: service_requests |
| support | `/support-tickets` | CONTRACTOR, PAINTER, ADMIN, CUSTOMER, SUPPORT | Communication | role/menu visibility; badge: support_tickets |
| recovery | `/support-workspace` | SUPPORT | Communication | role/menu visibility |
| support-staff | `/support-staff` | ADMIN | Communication | role/menu visibility |
| services | `/master-services` | CONTRACTOR | Settings | role/menu visibility |
| catalogue | `/master-services` | ADMIN | Business Setup | role/menu visibility |
| reports | `/reports` | CONTRACTOR, ADMIN | Business Setup | role/menu visibility |
| settings | `/settings`; aliases: /provider-profile, /applicator-profile, /appearance, /contractor-theme | CONTRACTOR, PAINTER | Settings | role/menu visibility |
| subscription | `/my-packages` | CONTRACTOR, PAINTER | Business Setup | role/menu visibility |
| packages | `/packages` | ADMIN | Business Setup | role/menu visibility |
| integrations | `/admin-integrations` | ADMIN | Business Setup | role/menu visibility |
| colors | `/colors-shades` | CONTRACTOR, PAINTER, CUSTOMER | Business Setup | role/menu visibility |
| activity | `/activity-log` | CONTRACTOR, PAINTER, CUSTOMER, ADMIN | Business Setup | role/menu visibility |
| appearance | `/appearance` | CUSTOMER, ADMIN, SUPPORT | Settings | role/menu visibility |
| profile | `/profile` | CONTRACTOR, PAINTER, ADMIN, SUPPORT | Account | role/menu visibility |
| customer-profile | `/customer/profile` | CUSTOMER | Account | role/menu visibility |
| security | `/account-security` | CONTRACTOR, PAINTER, ADMIN, CUSTOMER, SUPPORT | Account | role/menu visibility |

## Implementation record

Contractor navigation now reads: Dashboard; Customers & CRM; Properties & Measurements; Quotations; Work Management; Portfolio / Showcase; My Employees; Hiring & Network; B2B Subcontracting; Finance; Communication; Business Setup; Settings; Account. The previous Quick Actions group is absent from the sidebar; Add Customer, Add Property, New Quotation and Area Calculator remain available through the existing dashboard or page actions.

Painter navigation separates Find Work (Available Jobs, My Applications, Booking Requests, Availability & Calendar) from My Work (My Assignments, Work History, My Employment when in-house, My Earnings). Work History uses the existing Job Activity route with `?section=HISTORY`; section changes preserve unrelated query parameters and support browser back/forward. Customer, Admin and Support destination IDs and route visibility remain governed by the same registry role and employment rules.

Schedule pages now share a compact route-link bar for Work Schedules, contractor-only Reschedule Requests, and Completed Work & History. Existing pending/approved filters remain inside the reschedule page. Operational completed work stays distinct from `/completed-projects` Portfolio / Showcase. Hiring pages link existing Jobs, Applications, Bookings, Painter Contacts and Referrals. Existing `WorkOrderNetworkTabs` continues to connect Work Orders and Contractor Network. Invoice, receipt/payment, contractor revenue and admin finance destinations remain separate. Settings is the main navigation group for profile/business/service/appearance settings; `/contractor-theme` and other historical settings paths remain compatible and still resolve through their existing routes.

Primary navigation entries removed from the sidebar by the pre-existing workspace changes and retained as contextual actions: Add Customer (`/customers?action=add`), Add Property (`/properties?action=add`), New Quotation (`/quotations/new`) and Area Calculator (`/properties?calculator=1`). This Phase 3 pass adds no new route removals. All central navigation routes and aliases are checked against `App.jsx` by the focused navigation test.

Files changed for Phase 3 in this pass:

- `frontend/src/config/navigation.js`
- `frontend/src/config/navigation.test.mjs`
- `frontend/src/utils/painterModule.test.mjs`
- `frontend/src/components/HiringWorkspaceNav.jsx` (new)
- `frontend/src/components/ScheduleWorkspaceNav.jsx` (new)
- `frontend/src/pages/JobActivity.jsx`
- `frontend/src/pages/ApplicatorBookings.jsx`
- `frontend/src/pages/ApplicatorTeam.jsx`
- `frontend/src/pages/PainterContacts.jsx`
- `frontend/src/pages/WorkSchedules.jsx`
- `frontend/src/pages/WorkReschedules.jsx`
- `docs/plans/2026-10-17-phase3-navigation-ui.md`

Verification on 2026-10-17:

- Focused route and role tests: 14 passed.
- Frontend production build: passed.
- Frontend contract typecheck: passed.
- Frontend lint: exit code 0; reported existing warnings in unrelated preview, quotation, language, PDF and outsourcing files. No warning remained for the Phase 3 WorkSchedules import.
- Isolated navigation preview in headless Chromium: no console errors or horizontal overflow at 360, 390, 430, 490, 768, 1024 and 1440 px; Contractor, Painter, Customer and Admin destinations checked; keyboard-opened mobile drawer checked; painter Work History deep link checked.

Remaining verification limit: the browser smoke used the isolated navigation preview with simulated roles and mocked counts, not authenticated Django-backed screens. Django permission enforcement, live schedule data, actual reschedule filters, and browser/device-specific mobile bottom navigation require an authenticated end-to-end environment. No backend code, database migration, Phase 2 logic, live data or deployment target was changed by this Phase 3 pass.
