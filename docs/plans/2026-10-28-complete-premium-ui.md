# Complete premium UI implementation plan

Execution status, 29 October 2026: Batches A-G implemented. Final source, test, screenshot and route coverage evidence is in `docs/ui-transformation/final-report-2026-10-29.md` and `transformation-checklist.md`. The initial checklists below remain the acceptance specification; they must not imply that every live workflow was exercised. Of 100 production route attempts, 69 rendered fixtures, six redirected and 25 lacked fixture endpoints. Full frontend tests: 426 passed; supplemental user-requested Last activity field and analytics tests: 40 passed. No deployment. The additional read-only admin field was explicitly requested after the original frontend-only scope.

> **For agentic workers:** Use subagent-driven-development for isolated work and independent reviews. Preserve the existing dirty workspace. Do not commit, push or deploy.

**Goal:** Extend the approved Contractor pilot to every existing public and authenticated route, with module-specific accents, shared accessible controls and verified desktop/mobile presentation.

**Architecture:** Keep the existing routes, role checks, pages, APIs and all workflow state. Promote pilot navigation styles into a shared premium shell and apply semantic module tokens through a pure route-presentation map, never through new authorization rules. Enhance existing primitives and role-specific CSS rather than introduce replacement demo screens. Route motion animates existing DOM without remounting forms; dialogs keep native focus/inertness behavior. Public account screens receive a scoped presentation wrapper.

**Tech stack:** React 19/Vite 8/Tailwind 4/Recharts/Lucide/Plus Jakarta Sans. One requested animation dependency, Motion, imported through its small `motion/mini` entry only. No dashboard template or component-framework dependency.

## Audit and design contract

- [ ] Inventory every actual App route and source page, navigation roles and page guards; distinguish in-house PAINTER employment from a fictitious EMPLOYEE account role. Include SUPPORT and legacy aliases. Store route matrix in `docs/ui-transformation/`.
- [ ] Review duplicated styles/components and existing table/mobile/form handling; keep quotation/measurement grids and financial math untouched.
- [ ] Reuse the previous four-repository MIT review. Verify Motion's current licence, React compatibility and mini API from primary documentation before installation.
- [ ] Lock existing approved tokens: canvas #F7F9FC, ink #17243C, blue #2563EB, violet #7C3AED, emerald #10B981, orange #F59E0B; accessible darker green/orange text; 4px spacing scale, 20px panels, 12px controls, two soft shadows and 140/240/480ms motion durations. Keep Plus Jakarta Sans.

## Batch A — shared system, authentication and navigation

Files: `src/styles/contractor-saas-pilot.css` (promote approved shared scope), new `src/styles/premium-system.css`, new `src/styles/premium-auth.css`, new `src/config/routePresentation.js` and tests, new `src/components/premium/` motion/breadcrumb/primitives, `DashboardLayout.jsx`, `App.jsx`, `main.jsx`, shared `ui.jsx`, `ui/Dialog.jsx` and accessible select as needed. Auth presentation handled independently; no handler or auth-contract edits.

- [ ] Write route classification tests, verify failing before implementation. Each actual route gets a presentation module; metadata never decides access.
- [ ] Add shared module/role tokens, premium controls/cards/tables/status/state presentation, mobile-safe scrolling and print exclusions. Reuse existing list/grid switches, calendars, upload controls, steppers and confirmations; add no dead controls.
- [ ] Add a retained-state Motion mini entrance, reduced-motion listener and cleanup; preserve current routes/fields and focus. Add navigation breadcrumbs using only actual known destinations.
- [ ] Apply auth/public presentation and verify labels, password controls, validation, registration/recovery flows and no new network actions.
- [ ] Run focused tests, lint/typecheck; report Batch A and proceed.

## Batch B — Admin

- [ ] Style AdminDashboard and all actual admin modules through shared semantic cards/tables/filters plus scoped admin/analytics overrides. Keep real analytics APIs, charts, filters, user/session journey/detail UI and zero-data states; do not invent comparisons or activity.
- [ ] Test analytics admin guard and real response rendering with isolated browser responses, keyboard charts and empty states. Record batch report and proceed.

## Batch C — Contractor

- [ ] Apply CRM, leads, quotation/measurement, scheduling, work orders/hiring/team, attendance/wages, finance, communication/reports and settings treatments. Keep existing compact pricing layouts and numeric inputs, autosave, PDF/share actions, approvals and state transitions.
- [ ] Run quotation/financial/draft/navigation tests and responsive real component checks; record report and proceed.

## Batch D — Painter

- [ ] Apply the shared shell and specific emerald work/dashboard/job/assignment/profile treatments; preserve freelance employment detection, actions and live routes.
- [ ] Test freelance route/menu visibility, dashboard and core job list/detail/application controls with isolated fixtures; record report and proceed.

## Batch E — Customer

- [ ] Apply blue/emerald customer dashboards, property/connection/quotation/work-progress/service/review/account presentation. Preserve provider visibility, acceptance authority, finances and existing workflow steps.
- [ ] Test real component empty/populated states, responsive cards and source permission filters; record report and proceed.

## Batch F — Employee

- [ ] Apply orange/blue presentation to the existing in-house PAINTER account context: employment, assigned work, attendance/check-in approvals, earnings/wages/advances/history/photos and activation/account screens. Do not add or change account roles.
- [ ] Test employment context and existing check-in/status controls; isolated backend tests must retain contractor approval authority and record access. Record report and proceed.

## Batch G — shared consistency and regression

- [ ] Finish remaining actual routes (including SUPPORT and public share/profile screens), use the route matrix to detect omissions. Do not count an inaccessible/redirect-only page as a verified populated workflow.
- [ ] Native Python Playwright: all role dashboards and representative module screens at 360/390/430/768/1024/1440; route navigation smoke against every actual page where fixtures support it. Clearly classify real-component browser fixture tests versus actual backend tests. Capture role desktop/mobile screenshots and focused dense forms/dialogs.
- [ ] Run all frontend tests, contract typecheck/tests, lint and production build. Fix stale test loaders/assertions against actual existing behavior without weakening workflow checks. Run relevant backend/API permission/auth/analytics/financial tests through the existing dotenv-disabled ephemeral-schema wrapper only; no production DB/users/settings changes.
- [ ] Independent source/security/accessibility and visual review, correct concrete findings, then final verification. Report actual coverage, skips, warnings, outstanding issues and regression risks. No deploy.
