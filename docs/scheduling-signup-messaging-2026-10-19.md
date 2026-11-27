# Scheduling, registration and messaging updates — 19 October 2026

Implemented in the existing `frontend` React/Vite app and Django backend.

## Navigation and behavior

- **Work schedules ? Schedule quotation ? Scheduling method ? Contractor-authorized**: select an eligible latest quotation and authorize work dates without quotation/date approval through the customer portal. Draft, sent and viewed quotations are supported. Schedules display **Contractor-authorized**; customer acceptance remains truthful and the quotation is not automatically marked accepted. **Reschedule work ? Change dates** preserves the method and offers either portal approval or contractor authorization.
- Actual **Start work** still requires the existing advance-payment and worker-readiness checks. Closed/superseded quotations, invalid dates, unauthorized contractors and conflicting worker assignments remain blocked. Source, contractor and time are stored with an audit event; unchanged-date retries are idempotent.
- **Registration** for contractor, employee/painter, customer and customer-link activation shows Terms and Privacy document links with a continuation statement. No checkbox or forced scrolling. Current policy validation remains mandatory; acceptance is recorded only on submission with `REGISTRATION_SUBMIT`, without claiming the documents were scrolled. Legacy checkbox clients retain their scroll requirements.
- **Messages ? open conversation ? … beside composer** exposes existing media/file and paint-colour tools. The disabled Groups/Archived filters are removed. The composer expands, caps to the available viewport and follows the latest typed line; sending resets its size.
- Shared shortcut icons show border/surface feedback on hover and keyboard focus. Shared body text is 15px (previously 16px), section headings 18px (20px), dialog headings 20px (22px); smallest captions and 16px mobile inputs retain readability and controls keep touch target sizes.

## Verification

- 41 backend checks passed: new scheduling/consent checks plus existing schedule and cross-module workflow tests.
- 287 frontend tests passed; contract typecheck, scoped lint and final production build passed.
- Shared style browser probe: 2 tests passed, including hover/focus, stable dimensions and reduced-motion behavior.
- Chat real-browser test passed at 320, 360, 390, 430, 768 and 1440px, including actual API send, file preview/removal, palette, keyboard focus/dismissal, composer growth/cap/reset and reduced viewport. No browser errors or failed API responses. Physical phone keyboard behavior was simulated using viewport resizing.
- Scheduling/signup real-browser check passed: authorize a SENT quotation through the UI, confirm stored audit/source and truthful customer/quotation status, preserve method on reschedule, and open Terms for contractor, employee and customer signup. Four schedule widths (320/390/768/1440px) and signup mobile/desktop screenshots were inspected.

## Local schema

`jobs.0042_contractor_schedule_authorization` adds a separate authorization table, preserving existing schedule columns and records. The migration was applied locally after a SQLite backup and `PRAGMA quick_check`. Django reports no missing model migrations. User-owned backend 8000 and frontend 5174 remain the development services; temporary QA services and disposable PostgreSQL are separate.

Artifacts: `output/workspace-refinements/`, `output/chat-composer/`. Reusable scripts: `qa/scheduling_refinement_check.py`, `qa/chat_composer_check.py`, `qa/shared_style_check.py`.
