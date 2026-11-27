# Stitch-Inspired Application Theme Implementation Plan

> **For agentic workers:** Use inline execution in this session. Keep existing workspace changes intact; do not commit unrelated work.

**Goal:** Apply the approved Studio Painterly palette and visual language across the live React application without changing workflows, data, routes, or permissions.

**Architecture:** Retune the existing semantic CSS tokens in `frontend/src/index.css`, preserving legacy aliases and contractor profile color overrides. Refine the shared app shell and common page primitives, then update only screen-family styles whose hard-coded colors conflict with the approved visual direction.

**Tech Stack:** React, Vite, Tailwind CSS v4, shared CSS custom properties, Node's built-in test runner, Playwright browser QA.

## File map

- `frontend/src/index.css`: canonical color, typography, surface, radius, and focus tokens plus global primitives.
- `frontend/src/layouts/DashboardLayout.jsx`, `frontend/src/pages/AppearanceSettings.jsx`, `frontend/src/pages/ContractorSettings.jsx`, and `frontend/src/components/BusinessSettingsForm.jsx`: align the default workspace palette while retaining custom color selection.
- `frontend/index.html` and `frontend/public/manifest.webmanifest`: align browser/PWA theme chrome with cobalt.
- `frontend/src/components/sidebar.css` and shell styles in `index.css`: role-aware navigation and responsive header styling.
- `frontend/src/styles/application-ui.css`: shared page headers, cards, controls, tables, and dialogs.
- `frontend/src/pages/contractor-dashboard.css`, `customer-dashboard.css`, `admin-portal.css`, `finance-pages.css`, and `quotation-ui.css`: remove conflicting screen-family accents through semantic tokens where required.
- `frontend/src/utils/stitchTheme.test.mjs`: verify canonical palette values, contrast, and backward-compatible aliases.

## Tasks

### Task 1: Lock the approved theme with a failing token test

Add a Node test that reads `frontend/src/index.css`, extracts the `:root` custom properties, and checks the approved studio canvas (`#F8FAFC`), lavender-white surface (`#FAF8FF`), cobalt primary (`#2563EB`), deep indigo (`#1E3A8A`), emerald success (`#047857`), amber pending (`#B45309`), terracotta accent (`#EA580C`), and slate ink (`#0F172A`). Compute WCAG contrast for body ink on canvas and white, and confirm the old aliases (`--bp-brand`, `--bp-card`, `--bp-line`) still reference canonical tokens.

Run `node --test frontend/src/utils/stitchTheme.test.mjs`; first confirm it fails on the current palette. After Task 2, run it again and require a pass.

### Task 2: Update semantic tokens and shared controls

Update `:root` in `frontend/src/index.css` with the approved colors, `Plus Jakarta Sans` first in the font stack, studio canvas/surface layering, modest 8/12/16/24/32 spacing aliases, restrained card/panel radii, and cobalt focus/primary treatment. Keep body text contrast at 4.5:1 or higher and keep success, warning, info, and danger colors semantically distinct. Preserve all existing token aliases and respect reduced motion. Update `DashboardLayout.jsx` fallback primary/accent values to cobalt and amber while leaving server-provided company themes functional.

Run the theme test and `npm.cmd run lint` from `frontend/`.

### Task 3: Carry the system through the live shell and common page families

Apply the shared palette to the sidebar, top bar, mobile navigation, global page headers, metric cards, forms, tables, dialogs, empty/loading states, dashboard summaries, quotation workspaces, and finance registers. Replace conflicting hard-coded brand colors in the named page-family styles and theme settings with semantic tokens; retain status meaning, customer-specific business colors, custom user-selected colors, and existing page layouts. Use cobalt for primary actions, emerald for paid/completed, amber for pending, and terracotta only as a small painterly accent. Keep touch targets and visible keyboard focus intact.

Run `npm.cmd run lint` and `npm.cmd run build` from `frontend/` after each group of stylesheet changes.

### Task 4: Verify representative screens and responsive behavior

Use the existing preview/audit setup or the running Vite app to inspect Contractor Dashboard, Quotation Builder, Customer Payment History, and Work Orders at desktop and 390px widths. Check horizontal overflow, text contrast, active navigation, table/forms usability, and preserved live data. Run the relevant existing frontend audits plus the full available lint/build checks. Report any route that needs a component-specific follow-up instead of claiming a complete visual migration.

## Self-review

- All preview requirements map to Tasks 2–4.
- No route, API, role, or financial behavior changes are included.
- Theme overrides from contractor profiles remain supported.
- New tests target exact design tokens and measured contrast, not a mirrored component implementation.
