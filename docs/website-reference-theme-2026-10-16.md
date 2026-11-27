# Website reference theme — 16 October 2026

Applied the first user-supplied screenshot's visual system to the existing website: navy navigation, purple actions, cool canvas, rounded white surfaces, Plus Jakarta Sans and local service illustrations. The second screenshot's cobalt menu/plain dashboard was the version being replaced. Earlier native-mobile references are superseded.

The shared website shell and presentation components carry the theme across contractor, customer, painter, admin and support workspaces. Public authentication pages inherit the canonical typography and colour tokens. This is a shared visual migration, not a bespoke restructuring of every route.

## Changed files in this update

| Files | Change |
| --- | --- |
| `frontend/src/index.css` | Canonical reference palette, navigation colour, radii and shadows; existing aliases retained. |
| `frontend/src/styles/reference-theme.css`, `frontend/src/main.jsx` | Shared headers, cards, forms/navigation presentation, dashboard banner, metric layout, service row, mobile adaptation and compact language control. |
| `frontend/src/components/sidebar.css` | Navy menu, legible placeholder/foreground colours and consistent appearance across operating-system colour preferences. |
| `frontend/src/pages/ContractorDashboard.jsx`, `frontend/src/pages/contractor-dashboard.css` | Painting banner, quotation action, seven illustrated service links to the existing catalogue, updated default palette; existing live metrics, reminders and sections retained. |
| `frontend/src/utils/appTheme.js`, `frontend/src/layouts/DashboardLayout.jsx` | Complete former default colour pairs resolve to the new theme; other custom/mixed palettes retained. Failed profile reads use the same resolver. |
| `frontend/src/pages/AppearanceSettings.jsx`, `frontend/src/pages/ContractorSettings.jsx`, `frontend/src/components/BusinessSettingsForm.jsx` | New Bharath Premium preset/default. Coastal preset adjusted slightly so it remains selectable without matching the reserved former default pair. |
| `frontend/index.html`, `frontend/public/manifest.webmanifest` | Navy browser/PWA chrome and cool startup canvas. Share-target configuration retained. |
| `frontend/public/service-art/*.webp`, `design-references/reference-service-art/` | Seven local, transparent service images, delivery copies, original PNGs and generation prompt set. |
| `frontend/src/utils/appTheme.test.mjs`, `frontend/src/utils/stitchTheme.test.mjs` | Default migration, custom-colour preservation, canonical palette and contrast checks. |
| `frontend/src/preview/applicationUi/liveScreensAudit.mjs` | Development-only default/custom theme fixtures and report fixture; real components, no production route. |
| `qa/reference_theme_check.py`, `qa/reference_measurement_check.py`, `qa/quotation_creation_controls_check.py` | Responsive actual-component audits, menu/keyboard checks, populated measurements and themed quotation controls. |
| `docs/plans/2026-10-16-reference-website-theme.md`, `docs/plans/2026-10-16-contractor-ui-rollout.md` | Confirmed reference and implementation scope. |

Current dirty source copies were saved before editing under `backend/.qa-temp/reference-theme-before-20261016/`. No reset, stash, commit, push, deployment or database mutation was performed for this theme update. Earlier unrelated local edits remain in place.

## Behaviour preserved

No Django API, authentication, permission, financial/measurement calculation, approval, employment or contact model was changed. The dashboard retains its actual invoice statistic rather than inventing the payment statistic from the example screenshot. Overdue follow-ups and profile-completion reminders remain available below the service row. New service links open the existing catalogue; they do not introduce new taxonomy or category filtering.

The shared Truecaller target and private Painter/Customer contact flows remain intact. Operational actions use understandable Lucide icons and labels; the realistic raster artwork is used for dashboard service imagery.

## Verification

- **25 Node tests passed:** theme/default migration and contrast, mixed custom palettes, painter navigation/role visibility, shared contact parsing, POST share target, customer activation, popup input protection, list sorting, quotation submission and measurement-record ownership/revision behaviour.
- **23 actual screens × five widths passed:** 360/390/430/768/1440px, across all five roles and authentication pages. Checked page overflow, theme application, image loading and runtime errors. Screens include dashboard, customers/detail, properties, tasks, contractor network, invoices, catalogue, settings, quotations, measurements, schedules, work orders, Call Inbox, jobs and reports.
- **Navigation and fonts passed:** desktop collapse/expand, mobile drawer/Escape/focus restoration, custom theme preservation, and actual Plus Jakarta Sans font loading. A final focused recapture also covers the compact language-selector adjustment.
- **Accessibility:** axe WCAG 2 A/AA and 2.1 AA scan found no violations in the dashboard main region. Customer, Painter and Contractor list main-region scans also returned no violations; modal validation, dirty-form dismissal, Escape and focus restoration passed.
- **Populated measurement check passed at all five widths:** room editing, 600 sq.ft fixture totals, failed submission, retry, submitted state and no page overflow. No live writes.
- **Quotation controls passed at 360/390/430/1440px:** explicit creation buttons, labelled controls, validation associations and shortcut order, with the new stylesheet loaded.
- **Painter contact browser suite passed:** independent list/search, add, validation retention, duplicate handling, detail/back navigation, retry, five-width screenshots and overflow.
- **Shared-contact browser suite passed:** prefill, explicit save/category requirement, duplicate link, failed/offline-save retention, painter detail navigation, guest/role denial and actual service-worker multipart POST handling, plus all five widths.
- **Production build passed** with `VITE_API_URL=/api`; frontend lint returned exit 0 with existing warnings. The built files and local service images return HTTP 200 from port 4173.

The older `qa/measurement_layout_check.py` fails on obsolete selectors such as “Submit to customer” and “Painting area and saved totals”; current local components use “Submit” and “Saved measurement totals”. Its pre-existing contents were retained. The new populated audit above exercises the current controls instead.

## Visual evidence and local review

- Desktop dashboard: `qa/reference-theme/after/ContractorDashboard-1440.png`
- Mobile dashboard: `qa/reference-theme/after/ContractorDashboard-390.png`
- Customer list: `qa/reference-theme/after/Customers-390.png` and `Customers-1440.png`
- Mobile menu: `qa/reference-theme/after/navigation-mobile-390.png`
- Populated room: `qa/reference-theme/measurements/room-390.png`
- Other actual-screen screenshots and baseline comparisons: `qa/reference-theme/after/` and `before/`.

Local production/PWA preview: `http://localhost:4173/dashboard`. Development preview: `http://localhost:5173/dashboard`. The local production build uses the existing `/api` proxy, not a hard-coded live API.

## Limits

Browser runs used isolated HTTP/API fixtures and emulated viewport widths, not live production records or physical Android verification. Not every route, populated business state, language or upload/download path was manually audited. Google-hosted Plus Jakarta Sans still requires a successful initial font fetch; system-font fallbacks remain available. The two complete former stock colour pairs are intentionally treated as defaults; custom palettes with those exact pairs cannot be distinguished from old defaults without additional stored metadata. No deployment was performed.
