# Premium UI transformation and last activity field

## Delivered

Applied the approved premium system across the existing public and authenticated application, including Admin, Contractor, Painter, Customer, in-house Employee and Support. Reused actual routes, components and API data. The implementation includes module-specific colours, shared controls/cards/tables, responsive navigation, breadcrumbs, retained-state route entrances, reduced-motion support, skeleton/empty/error states, and an accessible dismissible success notification using actual save responses. Dense measurement/quotation layouts and existing financial calculations remain intact.

The final visual pass corrected mobile customer payment amounts wrapping across lines, preserved custom saved appearance colours, and removed the floating quick-action control from Messages so it cannot obstruct Send. SearchableSelect supports keyboard navigation and combobox semantics; Support operations use the existing native Dialog focus lifecycle. Employee remains the existing PAINTER account with in-house membership.

At the user's subsequent request, Admin people directories now include sortable **Last activity** date/time/timezone for customers, contractors, painters and employees. It uses recorded authenticated sessions and login timestamps, with an honest **No recorded activity** state. The existing CSV includes timestamps. This small additive admin API change is the only backend implementation in this UI task; no database schema, authentication handler, PostgreSQL, users or roles were changed. See [field implementation and verification](last-activity.md).

## Files and implementation map

- Shared tokens/surfaces: `frontend/src/styles/contractor-saas-pilot.css`, `premium-system.css`, `premium-roles.css`, `premium-auth.css`.
- Shell/public routing: `DashboardLayout.jsx`, `App.jsx`, `main.jsx`, `MobileBottomNav.jsx`, `FloatingQuickActions.jsx`, `config/routePresentation.js`, and reusable `components/premium/` components and tests.
- Shared controls: `components/ui.jsx`, `ui/Dialog.jsx`, `SearchableSelect.jsx` and tests; `pages/SupportWorkspace.jsx` and test.
- Role refinements: `pages/Dashboard.jsx`, `CustomerDashboard.jsx`, `InHouseApplicators.jsx`, `AppearanceSettings.jsx`; class-only treatments of Login, Register, CustomerRegister, ForgotPassword, VerifyEmail, InHouseEmployeeActivation, JoinProperty, CustomerShareLink, PublicContractorProfile and ShareContact.
- Last activity: `backend/application_analytics/last_activity.py`, additive fields in `backend/quotations/views.py`, `backend/quotations/test_admin_last_activity.py`, `pages/AdminDashboard.jsx`, `utils/lastActivity.js` and test.
- Dependency/licence: package manifest/lock, `THIRD_PARTY_NOTICES.md` and three public MIT notices. Installed exactly Motion 14.7.1 and imported only `motion/mini`; no reference template or demo was copied.
- Evidence/tooling: `qa/premium_ui_check.py`, `qa/premium_ui_supplement.py`, DEV fixture bundle, route checklist generator and reports in this directory.

The working tree already contained substantial unrelated changes, including analytics and business workflows. This map describes this rollout's scope; the full git diff must not be attributed to it. Existing changes were preserved. No commit, push or deployment was performed.

## Verification

- Final frontend tests: **426 passed, zero failed** (`qa/premium-ui/frontend-tests.tap`). Includes real component rendering, route/navigation contracts, financial/draft/permission regressions, new date formatting and Chat obstruction regression.
- Contract typecheck passed; **8 contract tests passed**.
- Final project lint exited 0, with existing unrelated warnings. New activity and Chat files produce no lint warning.
- Final production build passed. Existing production API URL guard was satisfied with a process-only `VITE_API_URL=https://api.example.com/api`; no environment file or deployment setting changed. Main application JS: 436.20 KB, gzip 137.48 KB. Build has plugin timing advisory output.
- Isolated backend UI-regression selection: **179 passed, one PostgreSQL-only skip, zero failures**. Separate new field + analytics regression selection: **40 passed**, including seven new field tests. These selections overlap; do not sum them as unique tests. Existing ephemeral-schema runner used synthetic credentials, private media, local email and an in-memory database; no business database was touched.
- Native Python Playwright used the actual application with intercepted, clearly labeled synthetic HTTP fixtures. **100 responsive checks**, **100 production route attempts**, **zero geometry failures and uncaught page errors**. Route outcomes: 69 rendered, six redirected, 25 limited by missing fixture endpoints; four DEV routes excluded. Eight main interaction assertions include mobile drawer Escape and native Support dialog focus/Escape/return. Six viewport widths: 360, 390, 430, 768, 1024 and 1440.
- Additional **16 responsive checks and 10 semantic/interaction checks passed**, with zero geometry failures or page errors: populated Chat, customer amounts, custom appearance, admin Last activity and Select. Evidence is recorded in `supplement.json` and [browser verification](browser-verification.md). All three admin directories have 390/1440 screenshots showing a timestamp and unknown state. There are 52 PNG screenshots; these remain clearly separate from real backend event-ingestion evidence.

## Coverage and limits

See [route checklist](transformation-checklist.md), [batch implementation notes](batch-progress.md), [backend evidence](backend-verification.md), [shared accessibility](shared-accessibility.md), and [browser evidence](browser-verification.md). Desktop/mobile screenshots for every actual role and representative public/module screens are under `qa/premium-ui/`.

Shared presentation is implemented across the inventory. This does **not** establish full live end-to-end success of every business workflow: 25 route attempts lack API fixtures, redirects are not populated workflow checks, and browser QA did not send email, accept work, post money, or modify production records. The original Contractor pilot real-data/API integrations were preserved; analytics screenshots use explicit QA fixtures and do not claim fictional activity is real.

Source/security review found no new permission, private-content collection, auth or calculation change in the reviewed presentation code. Automated focus and reduced-motion checks are not a complete screen-reader/WCAG audit. Custom palette contrast depends on the user's saved colours. A dependency audit retains two existing high advisories (follow-redirects and Vite), with no Motion finding; upgrade these in a separate dependency task rather than silently changing the build stack here.

Next: visually review the supplied role screenshots, fill the 25 missing route fixture contracts for fuller automated coverage, and run approved live/staging business journeys separately. Deployment and Phase 3 analytics were not started.
