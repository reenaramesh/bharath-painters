# Employee overtime wages in the existing web frontend

Authorized goal: each employee has a separate OT day wage, converted into an hourly rate and multiplied by approved attendance OT hours. Work stays in `frontend` and Django; preserve current screens, salary, permissions and attendance approval.

## Settings and calculation

Add an Overtime wages section in the employee Wages view. Save an optional OT wage per day and effective date. One OT day is fixed at 8 hours, explicitly confirmed by the user. Show the derived hourly rate and a four-hour example before save. Blank uses existing hourly/fallback salary behavior; explicit zero means zero OT pay. Use Decimal calculations and round final money to two places. Only verified owning contractors can change settings. Preserve an append-only rate history; changing rates does not reprice approved attendance.

Display the fixed 8-hour divisor beside the rate; do not add an editable divisor.

## Approval and ledger

OT applies to approved PRESENT attendance under the current status rule. Snapshot the hourly rate on first approval and use that rate when hours are subsequently corrected. Pending/rejected attendance does not earn OT. Use a separate unique OT attendance source alongside the existing unique base-earning source. Attribute correction entries to BASE or OVERTIME so corrections cannot contaminate each other. Preserve original postings, append reversals/corrections and make retries idempotent.

Additive migration supplies optional settings, snapshots, rate history and OT source. Normalize legacy OT source links and OT correction attribution without changing amounts. Existing records with no configured OT day wage keep their prior calculation. No automatic historical recalculation or ledger backfill.

## Existing web wage views

Retain base salary and day wages. Show approved OT hours and OT pay separately in the monthly register, alongside a total including base + OT. Employee monthly/yearly summaries include posted OT once, bonuses and net adjustments, minus advances. Payments remain separately visible. Preserve `payroll_summary.total` as base wages and add `gross_total`; retain existing API keys.

## Verification

Cover employee-specific rates, four-hour examples, precision, effective dates, snapshot/history preservation, ownership and invalid inputs, source uniqueness, repeated approval, hours corrections, rejection/reapproval, monthly/yearly totals and old records. Test the existing frontend with real browser navigation, settings save, loading/error/retry and phone/tablet/desktop captures. No mobile changes, commit, push or deployment. Apply only the tested local migration after a verified SQLite backup and migration-plan inspection.


Superseded for rate entry: the user subsequently approved direct **OT pay per hour**, with no daily wage/divisor in the UI. See `docs/plans/2026-10-19-hourly-overtime.md` and `docs/employee-overtime-2026-10-19.md`. Approval, snapshots and ledger safeguards remain applicable.
