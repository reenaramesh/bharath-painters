# SPEC.md — Clear, Friendly & Understandable UI Overhaul

> **Status**: `FINALIZED`
>
> **Context**: Following the Swiss Slate + Orange & Obsidian Pro theme rollout, users still experience the interface as cluttered ("too clumsy") because of 65 sidebar links across 16 groups, 10+ stacked dashboard panels, redundant floating controls, and technical jargon.

## Vision
Transform Bharath Painters (Web + Mobile) into a calm, friendly, self-explanatory workspace where Contractors, Homeowners (Customers), and Painters immediately see **"What matters today"** and **"What to do next"** in plain everyday language without hunting through menus.

## Goals
1. **Uncluttered Navigation** — Reduce daily sidebar clutter from 16 groups / 35+ links down to 6 plain-language task hubs (keeping all existing URLs and role permissions working).
2. **3-Second Home Dashboards** — Replace dense 10-panel dashboards with a calm 3-block layout: Greeting + Primary Action, "Needs Your Attention Today", and 4 Summary Cards + Recent Activity (with advanced charts tucked behind an optional toggle).
3. **Plain-Language & Guided Workflows** — Replace technical jargon with clear homeowner/contractor terms, add a visual 7-step Project Journey tracker, and give every empty state a friendly 1-click next step.

## Non-Goals (Out of Scope)
- Changing backend Django API routes, database schemas, or pricing/measurement formulas.
- Removing any existing feature pages (all deep routes remain accessible via hub tabs and direct URLs).

## Constraints
- Preserve all role-based access controls (`CONTRACTOR`, `PAINTER`, `CUSTOMER`, `ADMIN`, `SUPPORT`) and `menuVisibility` toggles.
- Maintain `44px` minimum touch targets, `16px` mobile input font sizes, and Swiss Slate + Orange / Obsidian Pro theme compatibility.

## Success Criteria
- [ ] Sidebar shows <= 6 clear groups on Contractor view (with rare/admin tools tucked cleanly in "More Tools" / Settings tabs), and `labour-feed` is visible to both Contractors and Painters.
- [ ] `ContractorDashboard` and `CustomerDashboard` open with a calm 3-block overview and no overlapping mobile floating action buttons.
- [ ] Customers and Contractors see a plain-language Project Journey bar and friendly empty states with 1-click CTAs.
- [ ] All frontend `oxlint`, `typecheck`, unit tests, and `vite build` pass.
