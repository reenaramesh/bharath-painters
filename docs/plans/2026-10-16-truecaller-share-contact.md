# Truecaller share contact implementation plan

Goal: Save reviewed shared contacts into contractor-scoped painter contacts or the existing CRM without account activation.

Architecture: Extend the existing PWA service worker and manifest. Use the existing customer endpoint with an explicit contact-only branch and CustomerSerializer validation. Add a contractor-owned painter contact referencing PainterProfile optionally; expose it in the existing directory. Keep Call Inbox untouched.

- [x] Add and run failing API tests for contact-only customers, duplicate lookup, painter creation, permissions and isolation.
- [x] Implement the scoped contact API, painter contact migration and opt-in CRM branch. Verify with Django tests and migration checks using a test database.
- [x] Add and run failing parser and service-worker tests. Implement shared payload extraction and POST redirect handling.
- [x] Build the review form with editable fields, required native category radios, remarks last, duplicate link and retained error state. Add painter contact detail and directory integration.
- [x] Verify API regressions, frontend build/lint, share POST interception and responsive browser behavior at 360/390/430px. Review input paths and authorization.

Workspace: Use latest dirty checkout as explicitly requested; do not reset, stash, commit, push or deploy. Additive migration only, no migration of the user's database during implementation.

Continuation: User asked to continue the remaining setup. Applied only accounts.0038 locally after SQLite backup and verified unchanged rows across all 109 existing business tables. Unrelated pending migrations remain untouched.

UI: Existing app font and blue/slate palette, 16px inputs, 44px targets, single-column contact form, native radios, visible focus and announced errors. No new visual theme.
