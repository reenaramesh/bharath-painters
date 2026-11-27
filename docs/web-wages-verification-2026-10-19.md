# Existing web wages verification

Scope: the existing `frontend` React/Vite employee workflow at `/in-house-applicators?section=wages`. The separate mobile application was not changed in this verification.

Navigation remains Employees & Attendance → Wages. The existing register uses `/api/jobs/in-house-applicators/?payroll=1&month=YYYY-MM`, showing approved earned days, dated daily rates (including “Varies”) and base wages. Bonuses/payments remain separate; employee links preserve the selected month. Existing layout, search and mobile table scrolling are retained.

Found and fixed a yearly-summary regression in `backend/jobs/views.py`: overtime had been accumulated from both attendance estimates and posted ledger rows, then added into a total whose existing monthly web definition excludes that separate amount. The year summary now records overtime pay once from its ledger and uses the same recorded earning + bonus + adjustments − advances definition as the monthly web summary. Overtime hours remain available. No ledger rows or business data were changed.

Evidence:

- The new overtime regression reproduced ₹250 instead of ₹125 before the fix. An existing regression also reproduced a yearly total of ₹575 instead of the expected ₹450.
- All 11 `jobs.test_employee_workflow` tests now pass on a fresh, isolated in-memory database, including approved/pending attendance, dated rates, owner access and yearly summaries. The test database was destroyed afterward.
- All 9 focused frontend payroll/attendance/directory checks pass. Production build passes.
- Real Chromium checked both the production build and running Vite frontend with synthetic API data: employee navigation, correct register values, name/ID search, selected month, empty state, error/retry, employee-detail month preservation and Year view. Five widths (360/390/430/768/1440) had no page overflow; phone and desktop screenshots were inspected. No JavaScript errors or write requests occurred.
- Separate read-only calls against the local payroll API returned 200 for October and September. The frontend server on 5174 serves the actual `frontend` source; its payroll proxy returns the expected unauthenticated 401. Backend remains on 8000.

Reusable browser check: `qa/web_employee_wages_check.py --live`. Evidence is under ignored `output/workflow-connections/web-wages-*`. No database migration, deployment or application redesign was performed.


The later employee-specific OT feature supersedes the base-only totals described above. See [Employee overtime wages](employee-overtime-2026-10-19.md) for current behaviour and verification.
