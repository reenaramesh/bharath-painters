# Stitch work schedule design

Reference supplied by the user: `stitch_painter_job_status_dashboard.zip`, containing **Work checklist**, **Work status & notes** and the **Bharath Painter Field System** design specification. The archive was inspected as a reference; its demo scripts were not copied or executed.

## Implemented presentation

- Scoped blue/lavender field-work palette, existing Plus Jakarta Sans typography, green completed cards and amber active-status indicators.
- Project/quotation summary with real completion percentage, completed/active/remaining counts and a progress bar.
- Keyboard-accessible **Checklist** and **Status & notes** tabs. Customers receive **Checklist** and **Status**, without private-note controls.
- Filters for all steps and each existing status, with live counts and a recoverable empty result.
- Quotation lines group the checklist cards. Existing step names remain editable; large native checkboxes toggle Completed/Not started, while native status selectors retain all four statuses.
- One private note per quotation line. Desktop places the note alongside its checklist; mobile stacks the content. Status & notes shares the same line drafts and displays the latest saved update for each tracked line.
- Existing start/payment/date/painter rules, explicit per-line Save update, confirmation popups, concurrent-update protection and unsaved-draft recovery are preserved. Checkboxes update the draft; Save update publishes the line.

The reference's sample time clocks, paint consumption, snags, photo evidence, audio dictation, client sign-offs and report-sharing controls were not added to this presentation change. The interface displays existing persisted work data and supported actions. “Latest saved updates” is the latest saved tracker per line, not a new chronological audit-history feature.

## Files changed for this design update

1. `frontend/src/components/ScheduleWorkItems.jsx`
2. `frontend/src/components/schedule-work-items.css`
3. `frontend/src/pages/WorkSchedules.jsx` — pass the existing project context
4. `frontend/src/components/schedule-work-items.test.mjs`
5. `qa/schedule_work_items_browser_check.py`
6. This report

Generated screenshots: `docs/previews/stitch-schedule-work-2026-10-26/`. Reference extraction and execution logs are under ignored `output/`. No backend implementation, API, migration, production configuration or existing business-record changes were required.

## Verification

- **48 focused frontend tests passed**, including checkbox persistence, status filtering, shared drafts across tabs, read-only customer access, stale-status handling, errors and retained-draft recovery. Evidence: `output/stitch-work-tests-final.txt`.
- **Targeted lint passed without warnings.** Evidence: `output/stitch-work-lint-final.txt`.
- **Production build passed** with the process-only synthetic URL `VITE_API_URL=https://api.example.com/api`; no environment files were changed. Evidence: `output/stitch-work-build-final.txt`.
- Python Playwright exercised the actual disposable Django + React integration: keyboard tab selection, checkboxes, status filters, all status values, saved notes, explicit Start work, customer privacy and responsive layouts at **360, 390, 768 and 1440px**. Final evidence: `output/stitch-work-browser-final.txt`.
- Desktop and mobile screenshots of both views were visually inspected. Overflow checks use a 1000px viewport height; feature screenshots use a taller viewport to show the full section.

The browser workflow requires a fresh `backend/qa/schedule_work_browser_server.py` fixture server because it starts the seeded confirmed schedule. QA uses disposable records/signing keys and disables real email. No existing-account browser writes, deployment, push or real email sending were performed. Existing local frontend/backend services are preserved.

## Start work and acceptance feedback repair

Read-only inspection found confirmed local schedules with painter assignments still ASSIGNED. The existing backend requires each participating assignment to be ACCEPTED before starting, as well as confirmed advance payment and an eligible start date. The UI previously exposed Start work without checking acceptance and placed rejection feedback at the top of the page.

The schedule controls now display **Waiting for painter acceptance**, exclude DECLINED/RELEASED assignments from readiness, and offer Start work only after participating painters accept. Start errors appear beside the work controls and in the checklist section. Successful progress POST responses update the local schedule immediately, before refreshing related lists; a separate refresh failure therefore no longer leaves a successfully started schedule displaying CONFIRMED. Duplicate progress actions are locked during the request.

Normal flow: painter accepts the assignment from their own login -> contractor starts the schedule -> checkbox/status controls enable -> contractor updates steps and saves the quotation line. A completion checkbox marks that step Completed; use the status selector to mark it In progress or On hold. Step updates retain the existing explicit Save update operation and do not automatically complete the overall schedule.

Fresh evidence: **51 frontend tests passed**, including missing acceptance, successful start with failed related-list refresh and locally visible backend rejection reasons (`output/start-work-feedback-tests.txt`). Backend workflow regressions: **20 run, 19 passed, one PostgreSQL-only concurrency test skipped** (`output/start-work-feedback-backend.txt`). Targeted lint and production build passed with the synthetic HTTPS API URL. Real disposable API/browser verification passed painter acceptance -> start -> checkbox/status save, with the previous desktop/mobile/privacy checks (`output/start-work-feedback-browser.txt`).

Additional changed files for this repair: `frontend/src/utils/salesHandoffs.integration.test.mjs` and `backend/qa/schedule_work_browser_server.py` (disposable assigned-painter acceptance scenario). No backend implementation, permissions, API contract or production data was changed.

The existing local Django service was no longer listening during final checks. It was restarted using its existing virtual environment and `manage.py runserver 127.0.0.1:8000`, without environment changes. An unauthenticated schedule request returned the expected HTTP 401. The frontend remained running on 5173; disposable QA servers were stopped.
