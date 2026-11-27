---
phase: 2
plan: 1
wave: 1
---

# Plan 2.1: Decluttered Sidebar Chrome & Swiss Orange Styling

## Objective
Fix the cramped, scroll-heavy sidebar layout and override the legacy blue gradients so the side menu looks light, readable, and uses Swiss Slate + Orange (`#EA580C`) cleanly.

## Context
- `.gsd/SPEC.md`
- `frontend/src/components/Sidebar.jsx`
- `frontend/src/components/sidebar.css`
- `frontend/src/styles/contractor-saas-pilot.css`
- `frontend/src/styles/swiss-obsidian-theme.css`

## Tasks

<task type="auto">
  <name>Declutter Sidebar header, search, and footer height</name>
  <files>frontend/src/components/Sidebar.jsx, frontend/src/components/sidebar.css</files>
  <action>
    - Move the sidebar collapse toggle into the brand header row as a clean compact icon button instead of a full-width 44px button row above search.
    - Show the `Search menu` input only when a role has > 12 visible sidebar entries (such as Admin) or inside mobile/search toggle, so 8-9 item menus start immediately with `Dashboard`.
    - Replace the 4-row fixed sidebar footer (`Digital Profile`, `Account Security`, `Share App`, `Logout` — ~210px height) with a compact 1-row action bar (`My Account` icon+label, `Share` icon button, `Logout` icon button, all >=44px tap targets) while keeping full Profile/Security/Settings links in Topbar's user menu.
    - Keep `data-popup-protection="readonly"`, keyboard focus trapping on mobile drawer, and ARIA attributes intact.
  </action>
  <verify>cd frontend; node --test src/config/navigation.test.mjs</verify>
  <done>Sidebar top chrome + footer consume ~110px less vertical space so all primary links fit without inner scrollbars on laptop screens.</done>
</task>

<task type="auto">
  <name>Fix legacy blue active-pill and brand logo CSS specificity</name>
  <files>frontend/src/styles/contractor-saas-pilot.css, frontend/src/styles/swiss-obsidian-theme.css</files>
  <action>
    - Neutralize the hardcoded `#2563eb`/`#4c8bff` linear gradients on `.ws-nav-logo` and `.ws-nav-link.is-active` in `contractor-saas-pilot.css` and match full selector specificity in `swiss-obsidian-theme.css`.
    - Ensure active link uses Swiss Orange (`#EA580C`) background with crisp `#FFFFFF` text & icon in both Swiss Slate (light) and Obsidian Pro (dark) modes.
  </action>
  <verify>cd frontend; $env:VITE_API_URL="https://bharath-painters-api.onrender.com/api"; npm.cmd run lint; npm.cmd run build</verify>
  <done>Active navigation item and logo badge render in Swiss Orange without blue gradient override; build exits 0.</done>
</task>

## Success Criteria
- [ ] Sidebar active link and brand icon match Swiss Orange `#EA580C` (no `#2563eb` override).
- [ ] Primary menu starts cleanly near the top with a compact 1-row footer.
