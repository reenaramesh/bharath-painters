# Scheduling, signup, messaging and shared UI refinements

User-authorized scope in the existing `frontend` web app:

1. Add a contractor-owned option to set work dates and proceed without awaiting customer portal quotation or date approval (user explicitly confirmed this scope). Preserve the customer proposal/acceptance flow and distinguish contractor authorization from customer acceptance. Allow eligible draft/sent/viewed quotations in the new path without marking them customer-accepted; reject cancelled/rejected/expired/revision-requested and superseded versions. Reuse current authority, date/family/roster conflict checks. Keep advance and worker-readiness checks for actual work start. Store source, authorizing contractor and timestamp, with an audit event.
2. For signup roles, show existing Terms/Privacy documents as links with a clear statement that continuing registration accepts them. Remove forced document scrolling and checkboxes. Submit explicit acceptance/current policy only on actual registration; retain server policy validation and truthful consent evidence. Preserve older-client contracts where feasible.
3. Chat: put media attachment and colour palette actions in a three-dot menu; remove group and archived sections from the UI; expand the composer while typing and keep the latest typed line visible. Preserve existing messaging/upload APIs and records.
4. Shared shortcut icon boxes: hover/focus should highlight their border and surface consistently.
5. Reduce shared typography a few pixels, preserving readable small labels, 44px touch targets and 16px mobile form text where needed to prevent zoom.

Execution uses subagent-driven-development for the independent registration, chat and shared-style tasks. Root owns schedule models/API/UI/tests and integration. No overlapping file edits, commits, deployment or production data changes. Backend/schema/consent security changes receive independent review before local migration. Use disposable PostgreSQL and real web browser verification; preserve existing user frontend 5174/backend 8000.

Verification: failing targeted regression tests first; role/ownership/audit and old schedule/start behavior; signup policy/error/retry and acceptance recording; composer/menu/keyboard/mobile behavior; shortcut hover and density screenshots; full relevant frontend checks/build; reviewed migration plan and backup if local schema change is required.
