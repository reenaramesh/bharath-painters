# Local analytics activation correction

The user reported no new data in Application Analytics after Phase 2 delivery. Investigation found that the normal development app at localhost:5173 uses the backend on 127.0.0.1:8000 and the workspace's backend/db.sqlite3. That database had no analytics tables or applied analytics migrations. Earlier verification had exercised disposable databases and had not activated the user's working development database.

Confirmed Django's configured connection was exactly the local workspace SQLite file before changing it. Created a consistent SQLite backup with the backup API and verified its quick_check result. Backup: backend/.qa-temp/analytics-local-activation/before-analytics-20261027-192840.sqlite3.

Applied only the planned analytics migrations:

- application_analytics.0001_initial: OK
- application_analytics.0002_analyticsreportaccess_analyticsevent_action_and_more: OK

No business records, account roles or credentials were changed. No hosted environment was deployed or modified.

Verified collection through the user's already-authenticated local Chrome app, including Dashboard, Customers, scrolling and Properties. Then ran the actual report services against this same persistent database. Snapshot: one active account, two sessions, four module visits, four screen views, 154,313 ms engagement and 37 events, including scroll milestones. The individual timeline returned 37 actual events. No analytics data was seeded or copied from QA fixtures. Safe aggregate evidence is saved in backend/.qa-temp/analytics-local-activation/verification.json.

Reload Admin → Application Analytics and use Refresh reports with the intended role/module/user/date filters. Admin browsing is excluded from collection; normal account usage supplies report data. Collection begins with activation and does not reconstruct historical activity that was never recorded.
