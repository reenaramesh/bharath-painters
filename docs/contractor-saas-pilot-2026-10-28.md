# Contractor SaaS pilot — 28 October 2026

Frontend-only visual pilot for the existing Contractor workspace. No Django source, PostgreSQL data/schema, authentication policy, package dependency, hosting configuration, push or deployment was changed for this task. The workspace already contained extensive unrelated changes; those were preserved.

## Audit and reference review

The application uses React 19.2.8, Vite 8.2.1, Tailwind 4.3.3, Recharts 3.10.1, Lucide 1.31 and Plus Jakarta Sans. Existing components already provide KPI cards, panels, service illustrations, shortcuts, notifications, global search, drawer focus handling and mobile navigation. The dashboard uses real CRM, invoice, subscription and payment APIs. Existing theme styles overlap and `.contractor-shell` is also used by other roles, so the new styling is scoped to the explicit Contractor-only `.bp-saas-pilot` class, with dashboard body changes further scoped to `.pilot-dashboard`.

All four requested projects were inspected, including licence/package files and representative components:

| Project | Components studied | Licence and compatibility |
| --- | --- | --- |
| [ShadcnDashboard](https://github.com/shadcndashboard/shadcndashboard) | [Modern layout](https://github.com/shadcndashboard/shadcndashboard/blob/main/src/views/dashboards/modern/index.tsx), [sales card](https://github.com/shadcndashboard/shadcndashboard/blob/main/src/components/dashboards/modern/total-sales.tsx) | [MIT, copyright 2026 ShadcnDashboard](https://github.com/shadcndashboard/shadcndashboard/blob/main/LICENSE). Similar React 19/Vite 8/Tailwind 4 stack; its large component ecosystem and sample data are unnecessary here. |
| [Premium SaaS dashboard](https://github.com/Aftab7721/premium-saas-dashboard) | [StatCard](https://github.com/Aftab7721/premium-saas-dashboard/blob/main/src/components/ui/StatCard.tsx), [WelcomeSection](https://github.com/Aftab7721/premium-saas-dashboard/blob/main/src/components/dashboard/WelcomeSection.tsx) | [MIT, copyright 2025](https://github.com/Aftab7721/premium-saas-dashboard/blob/main/LICENSE). React 18, Tailwind 3, Recharts 2 and Framer Motion 11; components cannot simply replace this application's current stack. |
| [Magic UI](https://github.com/magicuidesign/magicui) | [Bento grid](https://github.com/magicuidesign/magicui/blob/main/apps/www/registry/magicui/bento-grid.tsx), [number ticker](https://github.com/magicuidesign/magicui/blob/main/apps/www/registry/magicui/number-ticker.tsx) | [MIT, Magic UI](https://github.com/magicuidesign/magicui/blob/main/LICENSE.md). Its motion/shadcn wrappers and monorepo tooling are unnecessary for this pilot. |
| [Motion Primitives](https://github.com/ibelick/motion-primitives) | [Animated group](https://github.com/ibelick/motion-primitives/blob/main/components/core/animated-group.tsx), [transition panel](https://github.com/ibelick/motion-primitives/blob/main/components/core/transition-panel.tsx) | [MIT, copyright 2024 ibelick](https://github.com/ibelick/motion-primitives/blob/main/LICENCE.md). Next/React 18/Motion-based examples informed restrained transitions; no framework or animation library was imported. |

MIT requires retaining copyright and permission notices when copying substantial source. This pilot implements original local components/CSS, reuses existing project assets, and copies no reference source or demo data. No reference source attribution is required in the product UI. The links above record design provenance.

## Working features

- Contractor desktop sidebar, top navigation and mobile bottom navigation have a consistent blue workspace treatment. Existing destinations, permission filtering, search, notifications, rail mode and drawer focus handling remain in place. Compact bottom-nav labels retain their complete accessible names.
- Welcome card, four colour-coded real-data KPIs, keyboard-readable monthly receipt bars, customer pipeline, quotation pipeline, quick actions and all existing CRM sections. Zero receipts have zero-height bars. Quotation stages describe the recent quotation sample, rather than claiming to summarize every quotation.
- Existing 3D service illustrations, layered surfaces, local colour/spacing/type/motion tokens, short dashboard entrance, finite chart reveal and visual count-up. No new dependency. Route contents are not keyed/remounted for an exit animation.
- Initial skeleton, explicit unavailable/empty states, independent feed retry, successful refresh confirmation only after a successful response, and retained business data after a failed refresh.
- Recent jobs from `/jobs/list/` and activity from `/quotations/activity-logs/`, gated by existing module visibility. Each shows at most four rows. Jobs are the backend's current/unexpired own posts, not complete job history. Activity renders action/module/time only, excluding description, metadata and private content. Requests abort/ignore stale responses after account changes or unmount.
- Reduced motion disables pilot animations. Animated visual values have a separate exact final screen-reader value, and continue to update correctly when motion preference changes.

## Changed files for this pilot

| File | Purpose |
| --- | --- |
| `frontend/src/styles/contractor-saas-pilot.css` | Scoped tokens, shared shell, dashboard, responsive states and motion |
| `frontend/src/main.jsx` | Load pilot stylesheet after existing theme layers |
| `frontend/src/layouts/DashboardLayout.jsx` | Explicit Contractor-only scope |
| `frontend/src/components/MobileBottomNav.jsx` | Existing short labels on Contractor mobile navigation |
| `frontend/src/pages/Dashboard.jsx` | Skeleton and refresh retention/result |
| `frontend/src/pages/ContractorDashboard.jsx` | Pilot composition and actual-data visual hierarchy |
| `frontend/src/components/dashboard/PremiumDashboardComponents.jsx` | Optional animated metric and tone classes |
| `frontend/src/components/dashboard/PilotMotion.jsx` | Reusable accessible number reveal and skeleton |
| `frontend/src/components/dashboard/PilotMotion.test.mjs` | Final value, reduced-motion refresh and cancellation regression |
| `frontend/src/components/dashboard/ContractorWorkspaceFeed.jsx` | Real role-scoped recent jobs/activity |
| `frontend/src/components/dashboard/ContractorWorkspaceFeed.test.mjs` | Source, privacy, permission, retry and stale-account tests |
| `qa/contractor_saas_pilot_check.py` | Native Python Playwright visual/state/navigation checks; every business API request intercepted |
| `docs/plans/2026-10-28-contractor-saas-pilot.md` | Scope and implementation plan |
| This report and `qa/contractor-saas-pilot/` | Verification results and visual evidence |

## Verification

- Focused navigation/dashboard/feed/motion tests: **18 passed** after review corrections.
- Contract typecheck: **passed**. Contract tests: **8 passed**.
- Full existing `.test.mjs` suite: **405 passed, 3 failed**. Independent review confirmed the failures do not import the pilot: two stale source-text assertions in `workspace-ui-requests.test.mjs` expect `min-height:180px` in the existing Tasks stylesheet and literal `title="Leads"` in the evolved Leads page; the quotation permission test's loader resolves the prior `QuotationScheduleCard.jsx` import to a nonexistent `.js`. These unrelated workflow/test files were not changed by this pilot. Full details are in `qa/contractor-saas-pilot/node-tests.tap`.
- Lint: exit 0, existing warnings remain in unrelated files; no pilot warning. `qa/contractor-saas-pilot/lint.txt` records output.
- Production build: the default local environment lacks `VITE_API_URL`, and the existing production guard correctly refuses it. The build passes with a process-only HTTPS API URL using the repository's documented Render example; `.env` and deployed settings are untouched. No network request or deployment occurs during build. Build log: `qa/contractor-saas-pilot/build.txt`.

Native Python Playwright checks passed: desktop 1440px and phone widths 360/390/430px, plus 768px tablet; no horizontal overflow, no clipped bottom-navigation labels, and no page errors or unexpected mutations. Verified rail/search, mobile drawer Escape/focus return, exact KPI values, zero-height receipt bars, actual feed field projection, refresh success and failed-refresh retention, empty/error/retry/loading states, reduced motion, finite entrance motion, and exclusion of the Painter role from the pilot scope. Two source-review issues (DOM/focus order and an animation cleanup retaining an old number) were fixed before final verification.

Results are recorded in `qa/contractor-saas-pilot/verification.json` and `browser-check.txt`. Final browser command: `backend/venv/Scripts/python.exe qa/contractor_saas_pilot_check.py` (existing Playwright 1.64.1 environment), exit 0. Request counters cover the entire multi-reload development-mode suite, including StrictMode and existing transient-read retries, rather than a single production page load. Screenshots use explicitly labelled, synthetic **browser-only QA records**, with all business API methods intercepted; the application itself continues to request real authenticated APIs. No QA records were written to Django/PostgreSQL and the screenshots are not evidence of live business activity.

Visual evidence: `desktop-1440-fold.png`, `desktop-1440.png`, `mobile-360-fold.png`, `mobile-390-fold.png`, `mobile-430-fold.png` (and their full-page versions), `mobile-768.png`, `mobile-navigation-390.png`, `refresh-success.png`, `empty-mobile-390.png`, `error-mobile-390.png`, `loading-mobile-390.png`, and `motion-complete-390.png` in `qa/contractor-saas-pilot/`.

The pilot development server is available at `http://127.0.0.1:5181/dashboard`. Port 5173 was already serving another project, so that server was left untouched. The preview application uses existing authenticated APIs; only the isolated QA browser intercepted them.

## Risks and next step

Existing global theme rules remain extensive; the explicit scope and high-specificity local selectors isolate the pilot, but future theme changes should rerun the phone/role checks. The feed endpoints do not offer pagination controls: the activity API caps at 500 and the client displays four; a smaller server-side feed response would be a separate backend improvement. Backend APIs and business workflows were not changed or exhaustively retested end-to-end in this visual-only pilot. Browser verification covers Chromium; physical iOS/Android and Safari remain useful follow-up checks.

Stop here for visual approval. Do not extend this visual design to Painter, Customer, Employee, Admin or Support until approved. No push or deployment.
