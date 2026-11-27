# Compact dashboard quick actions — 11 October 2026

Contractor, Customer and Painter dashboards now reuse one compact shortcut strip on mobile, tablet and desktop. The icon appears above an 11px regular-weight label. Icons are 44px square with 21px Lucide symbols; shortcut targets remain at least 44px high. The section title is 12px with medium weight. Horizontal scrolling, keyboard focus and existing navigation permissions are retained.

Contractor quick actions include Add customer, New quotation, Messages, Follow-ups, Site visits and Sub network (the existing Contractor Network route), alongside the existing permitted destinations. The separate Manage work shortcut and duplicate Customer quick-action section were removed. Work schedules remain accessible through the Work shortcut and existing navigation.

Customer and Painter use the same layout with their existing role-specific destinations. Contractor-only CRM, site visits and network links are not exposed to them. Painter employment-based filtering remains unchanged. Scan QR and Share App retain their handlers and now match the compact styling. No backend production code, business data, pricing, API contracts or mobile application files changed; nothing deployed.

## Changed files

| File | Change |
|---|---|
| `frontend/src/components/MobileDashboardShortcuts.jsx` | Shared responsive strip, requested Contractor destinations and all-width option. |
| `frontend/src/components/dashboard-shortcuts.css` | Scoped compact sizing, icon/label order, normal label weight, scrolling and focus styles. |
| `frontend/src/components/ShareAppButton.jsx` | Shortcut appearance matches shared strip; sharing behaviour unchanged. |
| `frontend/src/pages/ContractorDashboard.jsx` | Replace separate tools/Manage work rendering with shared strip. |
| `frontend/src/pages/CustomerDashboard.jsx` | Replace duplicate desktop actions with one shared strip. |
| `frontend/src/pages/customer-dashboard.css` | Remove seven conflicting customer-only shortcut overrides. |
| `frontend/src/pages/Dashboard.jsx` | Painter uses shared strip at all widths. |
| `backend/qa/dashboard_shortcuts_verification.py` | Opt-in isolated browser regression and screenshots. |
| This report and `docs/previews/dashboard-shortcuts/` | Verification record and visual artifacts. |

Checkpoint: `refs/checkpoints/dashboard-shortcuts-2026-10-11`, commit `6331c5d3677ee5f5bea0faf06b4836490d9f1e59`. Normal Git index and existing changes preserved.

## Verification

- Existing menu visibility and dashboard invoice count tests: **2 passed, 0 failed**.
- Scoped oxlint: **passed**, no warnings after removal of an unused import.
- Production frontend build: **passed**.
- Native Python Playwright with an ephemeral Django database and synthetic Contractor, Customer and freelance Painter accounts: **passed**. Checked 360px, 390px, 430px, 768px and 1440px, one strip per dashboard, icon dimensions, label size/weight/order, mobile horizontal scrolling, end-of-strip navigation, Messages navigation and absence of contractor-only shortcuts for other roles. No page errors, unexpected HTTP failures or business writes.
- Screenshots captured under `docs/previews/dashboard-shortcuts/`: full dashboards and scrolled shortcut strips. Representative mobile and desktop images inspected. Customer's previous 36px override failed the first browser run; removing that override restored parity before the passing run.

The isolated browser check verified existing shared destination links, not the full downstream business workflow of every module. In-house Painter and Admin dashboards were not separately browser-tested. QR camera hardware and native sharing were not exercised; their handlers are unchanged. No before/after screenshot comparison is claimed; the initial audit inspected the previous implementations.

See `docs/previews/dashboard-shortcuts/browser-results.json` for the actual role links and screenshot inventory.
