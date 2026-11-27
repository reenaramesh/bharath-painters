# Employee overtime wages — 19 October 2026

Implemented in the existing `frontend` web application and Django backend.

## Where to use it

Open **Employees & Attendance → Wages → select an employee → Overtime wages**. Enter **OT pay per hour**, choose its effective date and save. Each employee can have a different rate. OT stays recorded in hours; there is no daily wage or hours-per-day control.

Example: ₹100 per OT hour × 4 approved OT hours = ₹400. With ₹500 base wages, the register total is ₹900.

Record the employee's overtime hours in attendance and approve attendance through the existing flow. Pending/rejected attendance does not earn OT. The current attendance rule applies OT to PRESENT records. The monthly register shows base wages, OT hours, OT pay and total; employee monthly/yearly summaries include recorded OT once.

Blank hourly OT pay retains the existing hourly/salary fallback. An explicit zero means zero OT pay. Saved rates have effective dates and history. Approved attendance retains its saved hourly rate when settings change; correcting its hours appends a ledger correction without changing the original posting. Settings changes do not automatically backfill past earnings.

## Verification

- 33 focused backend tests passed after the hourly change, covering rates, validation, ownership, migration, approval retries, separate base/OT sources, rate snapshots, corrections, summaries and existing employee workflows.
- 275 frontend tests and 8 contract tests passed. Type checking, lint and production build passed.
- Real browser journey against disposable Django/PostgreSQL passed: failed-save retry, ₹100/hour settings (verified hourly request payload and absence of day controls), approval of four OT hours, separate ₹500 base and ₹400 OT entries, approval retry without duplicates, monthly/yearly totals, historical-rate preservation and correction to two hours (net OT ₹200, total ₹700). The run made 153 API requests and captured 35 screenshots, with no unexpected API or JavaScript errors.
- Responsive captures at 360, 390, 430, 768 and 1440 pixels. Browser verification checks document overflow and unexpected JavaScript/API errors.
- Independent review findings were resolved: snapshot first approval even with zero OT hours, migrate legacy approved/rejected OT sources safely, and expose the separate OT source in employee earnings.

## Local data

Backed up local SQLite and applied only jobs migration `0041_employee_overtime_rates_and_postings`. The migration adds settings/history/snapshots and normalizes legacy OT source attribution without changing ledger amounts. Browser transactions ran in a disposable test database; no employee OT settings or financial test transactions were created in the business database.

No mobile application changes, commit, push or deployment were part of this feature.

## Hourly settings update

The user superseded daily entry with direct hourly OT pay. The settings API now accepts `overtime_rate_per_hour` and exposes each history entry as `hourly_rate`. Existing daily API keys and database history remain compatible through an adapter; no schema/data migration was needed for this change. A previously configured ₹800/day rate appears as ₹100/hour, preserving its value. Mixed hourly/daily request fields are rejected. Existing fractional historical rates retain their precision on save.
