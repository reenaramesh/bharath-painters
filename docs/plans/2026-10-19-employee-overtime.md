# Employee overtime implementation plan

Use subagent-driven-development for independent frontend settings and summaries, then independent spec/quality/security review. Preserve the dirty shared workspace; no commit or push.

Goal: configure employee OT day wages and accurately include approved hourly OT in the existing web payroll.

- [x] Snapshot touched source into ignored `output/employee-overtime/baseline`.
- [x] Root: write failing backend tests; add optional settings/rate history and attendance snapshots, separate unique OT source and correction attribution; supply additive migration.
- [x] Root: implement owned GET/PATCH `/jobs/in-house-applicators/<pk>/overtime-settings/`, canonical rate/date validation, safe ledger posting and additive summary fields. Include OT once in recorded balances/year summaries.
- [x] Settings agent: new reusable `EmployeeOvertimeSettings.jsx` with derived-rate preview, fixed8hours/day, effective date, existing UI patterns, explicit save, errors retained, profile data/history display; component tests. Own only this new component/helpers/tests.
- [x] Summary agent: wire settings component into `EmployeeWages.jsx`; include OT pay in utility/month/year summaries and monthly register, keeping base fields and existing pattern. Own only those summary frontend files/tests.
- [x] Run isolated backend regression tests and frontend checks. Reproduce posting/correction bugs before fixing; do not use business DB for mutations.
- [x] Independent spec, quality and security review; fix findings.
- [x] Test web settings and four-hour attendance approval/ledger flow in browser, review responsive screenshots, verify no duplicate posting. Prefer disposable Django/DB; synthetic API browser checks are supporting evidence only.
- [x] Back up local SQLite, inspect/apply only new tested migration, read-only local verification; document exact results and cleanup owned infrastructure.


Superseded for rate entry: the user subsequently approved direct **OT pay per hour**, with no daily wage/divisor in the UI. See `docs/plans/2026-10-19-hourly-overtime.md` and `docs/employee-overtime-2026-10-19.md`. Approval, snapshots and ledger safeguards remain applicable.
