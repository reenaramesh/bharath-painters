# Admin directory: last activity

Added on 29 October 2026 at the user's request during the premium UI rollout.

Admin dashboard → Contractors, Employees (including freelance painters and in-house employees), and Customers now include a sortable **Last activity** column. The existing CSV download includes the ISO timestamp. On screen, dates include seconds and the administrator's browser timezone. Refresh reloads the current values; no polling was added.

`GET /api/quotations/admin-dashboard/` adds nullable `last_activity_at` to the three existing people arrays. Other response fields and permissions remain unchanged. The value is the latest available authenticated analytics session `last_seen`, successful login audit timestamp, or account `last_login`. No record means null, displayed as **No recorded activity**. This deliberately does not claim the person has never logged in, or that they are online now. Analytics uses its existing batched foreground tracking; delivery can be delayed until the next batch. Historical accuracy depends on retained records and existing tracking coverage.

Identity is resolved using the contractor/painter account ID or customer's linked `portal_user_id`. A contact without a portal account never inherits its contractor's activity. Employee is the existing in-house PAINTER account context, not a new role. Failed logins, profile edits by an administrator, and contact creation do not set this summary.

The lookup adds two grouped database queries for the whole directory, using existing user/session and audit relationships. It introduces no schema change, migration, credential collection, auth handler change, or new tracking API. The existing admin/superuser guard rejects ordinary users and SUPPORT before querying admin summaries. The field is absent from public profiles and team APIs. A subsequent explicit request extended the limited timestamp summary to connected customers in the customer directory, as described below; full activity reports remain admin-only.

Verification: seven new isolated backend tests cover latest sessions, successful versus failed login, unlinked contacts, employee membership, two-query lookup, admin authorization, and authenticated event ingestion through the actual API into the directory response. The combined analytics regression run passed 40 tests. Two frontend tests cover unknown/invalid timestamps and exact date/time/timezone formatting. Browser verification uses clearly labeled synthetic HTTP fixtures separately from these database/API tests; no production activity was invented.

Files: `backend/application_analytics/last_activity.py`, `backend/quotations/views.py`, `backend/quotations/test_admin_last_activity.py`, `frontend/src/pages/AdminDashboard.jsx`, `frontend/src/utils/lastActivity.js`, `frontend/src/utils/lastActivity.test.mjs`.

## Follow-up: Customer relationships → Customers

Added the same Last activity value to the actual `/customers` page, both desktop table and mobile cards. The table supports chronological sorting. Existing directory refresh and window-focus reloads retrieve the latest value, without adding polling or per-customer client requests.

The existing authenticated `/api/quotations/customers/` list now adds `last_activity_at` only for an explicitly CONNECTED relationship belonging to the requesting contractor. Saved, pending, disconnected, blocked and unrelated contacts receive no timestamp; the UI uses **Not available** for restricted relationships. Connected customers without activity display **No recorded activity**. The summary includes the existing persisted account `last_activity_at` alongside login and session evidence, so retained account evidence is not lost. The current page's linked accounts are loaded together and summarized in bulk. Pagination and private saved-contact representations remain intact. No model/migration change or new authorization to analytics reports was added.

Additional files: `backend/quotations/test_customer_directory_activity.py`, `frontend/src/components/customers/CustomerDirectoryRecords.jsx` and its test/CSS, `frontend/src/pages/Customers.jsx`, `qa/customer_directory_activity_check.py`.

Verification: focused frontend component/formatting/workflow tests **8 passed**; connected-customer and existing customer/admin regressions **40 passed, one PostgreSQL-only skip**. Project lint exited 0 with an existing Fast Refresh warning in the directory component; production build passed. Browser evidence is separately labeled synthetic and stored in `qa/premium-ui/customer-relationships-last-activity.json` and matching 390/1440 screenshots.
