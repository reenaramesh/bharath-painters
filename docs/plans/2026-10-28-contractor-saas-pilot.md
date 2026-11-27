# Contractor SaaS pilot

Scope: original frontend-only pilot using the existing React 19/Vite 8/Tailwind 4/Lucide/Recharts stack. Keep Plus Jakarta Sans and all existing authentication, route permissions, API integrations and workflows. Do not change backend/database, push, deploy or extend other role designs before visual approval.

1. Audit existing navigation, dashboard data, theme layering and dependencies; review the four requested MIT repositories and representative components. Preserve licence notices if any source is copied. Prefer original components and native motion; install no animation package.
2. Add a Contractor-only shell class and scoped tokens; style existing desktop sidebar, topbar and mobile navigation without changing their destinations, drawer focus management, badges or permission filters.
3. Refresh the real-data Contractor dashboard with layered KPI cards, restrained number/chart reveals, quick actions and clear chart labels. Preserve existing CRM sections. Add recent jobs and activity through existing authorized read endpoints with independent loading/error/empty states.
4. Add accessible initial skeleton, refresh feedback and reduced-motion handling. Avoid remounting route contents or form state for transitions.
5. Run existing frontend tests, contract checks, lint and production build. Exercise populated, empty, loading and failure states in native Python Playwright; inspect screenshots at desktop and 360/390/430px. Check keyboard/mobile drawer and other-role scoping.
6. Record changed files, test evidence, screenshots and regression risks. Stop for visual approval.

Workspace contains extensive unrelated changes from prior work; retain them. No commits or cleanup of unrelated files.
