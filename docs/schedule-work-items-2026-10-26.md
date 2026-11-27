# Work schedule quotation lines and work-step progress

Implemented on 26 October 2026 in the existing working copy. No commit, push or deployment was performed.

## Using the section

Open **Work schedules → View details → Work items & progress**, then expand a quotation line. The issuing contractor can add the applicable work steps, choose **Not started / In progress / On hold / Completed**, enter one private line note and save that line. Optional step suggestions include preparation, putty, primer, paint coats and inspection; no steps are assumed automatically.

Customers with existing schedule and progress permissions receive read-only scope and saved step statuses. Private notes and editor names are omitted from their API response. Painter and employee permissions are unchanged.

Steps can be planned before work starts. Progress recording requires the existing schedule to be in progress. Completed/cancelled schedules are read-only. Existing advance, assignment, completion, quotation approval and payment rules remain authoritative; these step statuses do not automatically complete the schedule or quotation.

## Persistence, privacy and conflicts

- New additive model/migration: `jobs.0043_schedule_line_progress`. One tracker per schedule/current quotation item, with saved scope, steps, note, editor, timestamp and version.
- Existing routes and financial responses remain unchanged. Added GET `/api/jobs/work-schedules/{id}/work-items/` and PATCH `/api/jobs/work-schedules/{id}/work-items/{item_id}/`.
- PATCH checks ownership, current quotation scope and version under quotation-then-schedule database locks. Stale/duplicate concurrent saves return 409 rather than overwriting another update.
- Viewing does not create tracker records. Deleted quotation lines retain previously saved read-only scope and work updates.
- Drafts are account/schedule/line scoped for the current visit. Closing details preserves them. Removed lines and lines becoming read-only expose retained drafts for recovery and confirmed discard. Navigation uses the existing unsaved-change guard.
- General activity logs retain operation/path/status, without copying private work notes or scope payloads.

## Verification evidence

| Check | Result | Evidence |
|---|---|---|
| SQLite work-step, customer/painter connection, scheduling and progress workflows | 46 run: 45 passed, 1 PostgreSQL-only concurrency test skipped | `output/schedule-work-workflows.txt` |
| Disposable PostgreSQL migration rehearsal | All migrations, including jobs 0043, applied successfully | `output/schedule-work-postgres-final.txt`, ignored cluster migration log |
| PostgreSQL work-step and connected customer/painter regressions | 26 passed, including simultaneous first-save conflict test | `output/schedule-work-postgres-final.txt` |
| Frontend component, scheduling handoff and navigation regressions | 44 passed, including 5 work-item component tests | `output/schedule-work-frontend-final.txt` |
| Django system check / migration drift | Exit 0 / no changes detected; expected development-email warning W001 | `output/schedule-work-checks.txt` |
| Full frontend lint | Exit 0; 43 warnings outside the changed feature files | `output/schedule-work-lint-final.txt` |
| Targeted lint | Exit 0; no warnings | `output/schedule-work-targeted-lint.txt` |
| Production build | Exit 0 with process-only `VITE_API_URL=https://api.example.com/api` | `output/schedule-work-build-final.txt` |
| Python Playwright against actual Django + React fixture servers | Passed save, separate statuses, draft retention, customer privacy, keyboard focus and no horizontal overflow at 360/390/768/1440px | `output/schedule-work-browser-final.txt` |
| Independent security review | Final source review found no remaining concrete issues after draft-recovery fixes | Agent review in this session |

The ordinary production build correctly rejected the local terminal's missing/public-HTTPS API URL before the synthetic-URL build. No guard was disabled and no environment file was edited. This build is validation only, not deployment verification.

Browser checks used disposable users, database and signing keys, with real email disabled. They were automated Chromium checks; desktop/mobile screenshots were also visually inspected. No walkthrough or writes using existing business accounts were performed. Screenshots are in `docs/previews/schedule-work-items-2026-10-26/`.

## Local migration and release boundary

Only jobs 0043 was applied to the verified local workspace SQLite database after a consistent backup. Existing user, quotation and schedule counts were unchanged. Backup: ignored `backend/.qa-temp/schedule-schema-backup-480e069a15/before.sqlite3`.

Other environments must apply the additive migration before using this section. Production migration, deployment and real-account smoke checks were not performed. Existing local frontend/backend services were preserved; temporary QA services were stopped after verification. Existing secrets and email configuration were not changed, and no real emails were sent.

The exact task file list is in `schedule-work-items-changed-files-2026-10-26.txt`; unrelated pre-existing working-copy changes were retained.

## Follow-up: status selection and compact UI

The original select silently disabled every progress option before the schedule started. It also prioritised the list's status over a fresher detail response, so an older CONFIRMED list entry could keep progress options disabled after the work had started.

The detail response now supplies the effective status when it belongs to the current list-state load. A subsequent parent-state change still updates the controls immediately and reloads details. Unstarted work has one explicitly locked selector, an explanation and an eligible **Start work** action using the existing confirmation and progress API. Date, advance and participating-painter rules have not changed. No automatic start or backend restriction bypass was added.

The section now uses a compact heading, completion bar, quotation rows, coloured native status selects, a smaller private note area and a clear save footer. The first line opens automatically; other line disclosures preserve their open state. Mobile controls stack without horizontal overflow.

Fresh verification for this follow-up:

- 46 focused frontend tests passed, including stale-list status selection, every status value and the explicit-start action (`output/schedule-ui-status-tests.txt`).
- 20 backend workflow tests ran: 19 passed; the PostgreSQL-only concurrency test was skipped in this SQLite run (`output/schedule-ui-backend-tests.txt`). The earlier PostgreSQL concurrency result above remains the evidence for database locking; it was not rerun for this frontend-only repair.
- Targeted lint passed with no warnings, and the production build passed with the process-only synthetic HTTPS API URL (`output/schedule-ui-lint.txt`, `output/schedule-ui-build.txt`).
- Python Playwright passed against actual disposable Django/React servers: all four status choices, confirmed schedule -> explicit start -> In progress step -> API save, draft retention, customer privacy and 360/390/768/1440px layouts (`output/schedule-ui-browser.txt`). Updated desktop/mobile screenshots were visually inspected.

This follow-up changes no backend implementation, database schema or existing business records. Existing local services were preserved and the temporary test services were stopped.
