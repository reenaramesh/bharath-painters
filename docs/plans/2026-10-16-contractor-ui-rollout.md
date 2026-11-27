# Contractor UI rollout

Reference: The user-approved current contractor home dashboard. Scope is the contractor web/PWA portal first; other roles and the native mobile project are deferred. Preserve latest local edits, every existing action/API/permission and all business calculations. Do not push or deploy.

## Confirmed reference ? supplied screenshots

The user supplied two desktop screenshots and selected the first: dark navy sidebar, purple actions, cool canvas, rounded white cards, Plus Jakarta Sans, a painting banner and realistic service icons. The second is the old cobalt-menu version to replace. Earlier native-mobile candidates and the initial people pilot are superseded as visual references.

The user expanded presentation scope to the whole website. See `docs/plans/2026-10-16-reference-website-theme.md` for the shared-theme implementation and verification. The native mobile application remains outside this web/PWA change.

## Design standard

Reuse the confirmed screenshot's navy/purple/cool-white palette and existing Plus Jakarta Sans. Apply shared tokens and primitives across roles and routes. Use local service artwork on the contractor dashboard, clear Lucide action icons in operational forms, and preserve every action, calculation, permission and API. Keep custom appearance palettes. No push or deployment.

## Rollout and review checkpoints

1. People pilot: Customers list/detail/add/edit/import surfaces, private Painters list/detail/add, Contractor Network list/profile/request. Review this representative batch against the approved home design before extending the system.
2. Properties, measurements and quotations, with calculation and draft regression tests.
3. Schedules, workforce/jobs and finance.
4. Messages, tasks, requests, support, reports, settings and remaining contractor routes.

## Pilot behavior inventory

Customers: connected/pending/declined/reconnect/blocked tabs, alphabet jumps, search/status filter, phone/WhatsApp, activation/resend, detail navigation, property counts, phone import/file upload/template/download/results, add lookup/create and existing-account behavior.
Customer detail: saved/connected representations, back navigation, contact and activation actions, edit fields/validation, approval/request actions, properties/quotations/payment history, follow-up and history actions. No data or visibility changes.
Painters: private owner list, search/pagination, manual add, duplicate view, category import, detail and call/WhatsApp; no login/verification/employment.
Contractor Network: contractor/request/history tabs, incoming accept/reject, find filters/location, profile/contact/project stats, invitation, request and work-order links. No permission or connection changes.

## Pilot implementation

- [x] Capture actual rendered baseline at 360/390/430/768/1440px with isolated QA fixtures.
- [x] Add failing keyboard/form behavior checks before changing modal implementation.
- [x] Build a shared module header and scoped people styles; use the existing home tokens.
- [x] Apply the header/icon/action standard to the three lists and their detail surfaces. Preserve the requested compact contractor-table pattern for Painters.
- [x] Refine customer forms with visible labels, native modal focus/escape and consistent controls; preserve requests and validation.
- [x] Run meaningful browser flows, error/empty states and five-width screenshots; inspect the images and keyboard behavior.
- [x] Run targeted existing frontend tests/build/lint, review diff and document results. Rebuild the local USB preview with /api.
- [x] Present this pilot for user review; later rollout batches remain pending.

Pilot validation: 17 focused Node tests; full six-screen/five-width Playwright check; targeted form/dirty-state checks; existing painter/share browser suites; axe 4.10.3 WCAG rule scan on the three lists at 390px; build/lint. Captured screenshots and report: `docs/contractor-ui-pilot-2026-10-16.md`.
