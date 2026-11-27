# Advanced behaviour analytics design

Scope is the user's Phase 2 request. Phase 1 was independently verified first on 27 October 2026: disposable PostgreSQL full migrations and 13 tests; SQLite analytics/auth regressions 34 tests; collector seven tests; real login/browser journey with actual ingestion, overview/ranking and 403 for ordinary users. Existing business data was untouched.

Purpose: explain observed application usage and completed or unfinished supported workflows.
Audience: authorized account-role ADMIN users on desktop and phone.
Direction: analytical workspace, continuing the existing Bharath Admin Analytics design.
Reference: GA4 exploration, with readable tables alongside visual paths.
Palette: existing white surfaces, navy ink, muted text and brand blue.
Type: existing dashboard font and hierarchy; no added font dependency.
Memorable: session paths connected to a chronological activity timeline.
Restraint: reuse existing components; no fabricated activity or business-content collection.

## Collection

Keep Phase 1 events and ingestion contract compatible. Add optional sequence, visit UUID, action ID, workflow UUID, previous canonical screen, reason and error-code fields. New kinds: login, navigation, screen_left, feature_action, workflow_started, workflow_completed, workflow_abandoned, error and session_ended. Every value uses a static allowlist; no arbitrary metadata, request/response bodies, DOM text, record IDs or raw URLs are stored. Feature events describe successful supported requests or explicit UI actions. Sharing means link copied or share handoff, never delivery. Attendance means submitted, never approval.

Sessions remain account/tab-bound, renew after 30 minutes of inactivity and successful login. Engagement counts foreground use only through 30 seconds after interaction. A page reload closes a visit, not a session. Explicit logout/idle events close sessions; old/incomplete sessions are reported as inferred timeouts after 30 minutes. Workflows carry random attempt UUIDs. Route departures abandon unfinished creation workflows; missing terminal events become inferred abandonment only when the session is closed/timed out. Errors use fixed classes only. Multiple in-house memberships do not duplicate usage; current app has one account role and no active role switch, with EMPLOYEE derived server-side from an active in-house membership.

## Storage and reporting

Additive migration adds event context, indexes and administrator report-access audit records. Preserve existing scope and daily usage tables. Admin-only behaviour APIs share strict date/role/module/user/device/session filters. Individual timelines require a user or session and paginate chronologically. Module drill-down includes distinct visitors, opens, active time, screen/feature ranking, scroll distribution, observed exits, workflow completion/error and device breakdown. Distinguish observed and inferred metrics; use unknown/null when no denominator exists.

Journeys preserve session boundaries and include screen transitions, exits and completed actions. Bound traversal and label any sampled/truncated coverage. Reports use indexed date/session queries and database aggregates. CSV export is bounded, admin-only, audited and formula-safe. Existing daily retention command removes expired raw, aggregate, session and access-audit records.

## UI and verification

Extend the existing page with User Analytics, Journey exploration and module detail URLs. Common applied filters remain visible. User search/table leads to sessions and timeline; selecting a session scopes the journey. Recharts engagement/device/scroll visuals have table equivalents. Native controls, visible focus, touch targets, responsive cards/tables, explicit loading/error/retry/empty/partial coverage states.

Tests cover backwards compatibility, strict metadata and role/ownership enforcement, deduplication, ordering/pagination, session/device filters, workflow inference, exports/audit/retention, foreground and lifecycle behaviour. Real React/Django browser journeys use disposable business fixtures and zero seeded analytics: contractor Measurements to saved quotation draft, painter Available Jobs to apply, customer shared property, employee attendance check-in. Record actual accepted events and inspect each account via admin reports. Rehearse migrations on disposable PostgreSQL, run backend/frontend suites, lint, build, browser responsive checks and independent security/spec review. No deployment, production database mutation or Phase 3 work is included.
