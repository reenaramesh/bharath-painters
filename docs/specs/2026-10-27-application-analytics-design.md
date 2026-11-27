# Application analytics: audit and proposed design

Status: the user's subsequent Phase 1 request approved a narrower implementation. Phase 1 is implemented and locally verified; see `docs/application-analytics-phase1-2026-10-27.md`. Broader funnels/adoption/insight work below remains future scope.

## Existing application findings

- Frontend is React 19 with React Router 7, Axios, Lucide, Tailwind and existing CSS. Recharts is not currently installed.
- `frontend/src/App.jsx` declares authenticated routes inside the existing protected dashboard layout, alongside public login, registration, sharing and activation routes.
- `frontend/src/config/navigation.js` provides actual module IDs, routes, aliases, roles, verification restrictions and employment restrictions. Reuse this source for tracking and eligibility rather than constructing a second navigation system.
- `BharathUser` has one stored role: CUSTOMER, CONTRACTOR, PAINTER, ADMIN or SUPPORT, and a unique optional Bharath ID. A separate EMPLOYEE authentication role does not exist.
- `jobs.ContractorApplicatorTeam` connects painters to contractors, supports employment type and multiple membership records. Attendance and salary records reference memberships. Employee reporting must preserve the PAINTER account role and derive employment context from authorized membership records.
- `AuthProvider` uses the existing Axios client and JWT session, refreshes the current user and handles session expiration. Initial inspection found no active-role switch in this provider; do not add an invented role-switching system.
- `quotations.ActivityLog` and its middleware already record mutation/login/download audit activity, including actor, module and response status. Keep this operational audit separate from engagement metrics. Do not count every successful mutation as a completed business workflow.
- Existing workflow models include JobApplication, WorkSchedulePainter, ApplicatorAttendance, SubcontractWorkOrder, WorkOrderAssignment and WorkOrderCompletion. Their actual transition handlers need individual inspection before adding verified milestones.
- Reuse existing PageHeader, StatCard, LoadingState, ErrorState and dashboard styling. Existing Reports and Activity Log screens remain independent.
- The working tree contains extensive unrelated modifications. Preserve all existing edits; add focused files and minimal integration patches. No deployment or database migration has been performed during this audit.

## Approach

Recommended: a dedicated Django `application_analytics` app with raw validated events, bounded session records and rebuildable daily aggregates, plus a reusable frontend collector and one admin workspace. This separates engagement reporting from existing audit records and supports retention independently.

Alternatives: extend ActivityLog (smaller initial change, but mixes audit retention and interaction semantics), or use an external analytics service (less local reporting infrastructure, but adds a provider and identity/privacy integration). The dedicated app best matches the requested PostgreSQL and admin permission architecture.

## Data and ingestion

Implement AnalyticsSession, AnalyticsEvent, ModuleEngagement, FeatureUsageAggregate, DailyUserAnalytics and DailyModuleAnalytics. Bind identity from request.user exclusively; validate any membership against that account. Store canonical module/screen/action IDs, UTC event time, event UUID, device class and capped engagement increments. Never collect raw URLs, query parameters, free text, DOM text, form values, exception messages, tokens or credentials.

Use authenticated POST `/api/application-analytics/events/` with atomic validation, bounded batches, body limits, account throttles and event UUID deduplication. Prevent session reassignment between accounts. Client workflow events and server-confirmed milestones remain distinguishable. Add indexes for period, user, module and role queries. Daily aggregation must be idempotent and preserve distinct-user semantics across dates. Retention and cleanup apply to identity-bearing aggregates as well as raw events.

## Frontend collection

Use canonical route templates and role-aware navigation matching, never instance IDs in screen names. Track module entry, screen views, transitions, deduplicated scroll milestones, foreground engagement and explicitly instrumented actions/forms. Exclude public authentication/sharing/activation pages and analytics self-traffic by default.

Count engagement only while visible and recently active. Use bounded memory queues, short request timeouts, capped exponential retries and account-scoped session state. Clear queued events on account changes. Analytics failures cannot block navigation or business actions. Do not globally capture input contents or arbitrary clicks.

## Admin workspace

Add an ADMIN-only Application Analytics navigation entry and route using the existing dashboard shell. Provide Overview, User Analytics, Module Analytics, Behaviour & Scroll Analytics, User Journeys, Feature Adoption, Errors & Drop-offs, Improvement Insights and Reports & Exports.

Use existing typography, neutral cards and existing accent tokens; use a compact GA-inspired section navigation and persistent labeled period/role/user/module/device filters. Support responsive stacked layouts and keyboard-accessible controls. Each section needs loading, genuine empty, retryable error and populated states. No demonstration numbers appear as collected metrics.

Reporting endpoints must independently enforce the actual ADMIN account role, paginate details, bound date ranges and export sizes, and apply the same filters to comparisons and exports. Authorized user lookup uses Bharath ID and existing permitted account details.

## Metric semantics

Active user: distinct authenticated account with qualifying activity in the stated window. DAU/WAU/MAU use explicit calendar windows. Sessions use account-bound session records with an inactivity boundary. Engagement time sums validated foreground increments; average divides by matching sessions. Engagement rate uses sessions with at least ten engaged seconds or a verified completion divided by matching sessions.

Module views count module-entry events; unique module users deduplicate accounts across the full selected period. Feature adoption divides distinct completing eligible accounts by eligible accounts, respecting role, employment and verification access. Where historical eligibility cannot be reconstructed, label the denominator as current eligibility. New users use account registration dates; returning users require prior qualifying activity. Zero denominators display unavailable rather than invented percentages.

Funnels use ordered verified milestones per documented workflow scope, with deduplication and a stated conversion window. Only ship funnels after their transition handlers and cross-role ownership are mapped. Insight rules show sample sizes, evidence and investigation suggestions; they never assert an inferred cause as fact.

## Delivery and verification sequence

1. Finish route/transition inventory and event allowlist; publish endpoint and calculation documentation.
2. Add models, additive migrations, secure ingestion and backend tests for identity, limits, membership and retries.
3. Add collector tests for navigation, idle time, visibility, scroll milestones and account changes; integrate into authenticated layout.
4. Implement filtered reporting, aggregation, cleanup, rankings and permissions tests with known event fixtures.
5. Build all nine admin sections, individual profiles, comparisons and bounded exports.
6. Instrument audited business transitions and implement scoped funnels and evidence-based insights.
7. Run backend tests, frontend checks and real browser-to-database-to-report verification. Inspect widths 360, 390, 430, 768 and 1440 pixels. Record query/performance observations and privacy handling.

Production readiness requires verified end-to-end ingestion/reporting, migration review against the target database and configured scheduling/retention. This audit does not establish readiness.
