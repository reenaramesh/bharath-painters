# Phase 2 real browser verification

Verified locally on 2026-10-27 against isolated SQLite business fixtures and the real React/Django application. No analytics events were seeded or posted by the test script. No existing database or deployment was modified.

Commands:

```powershell
& 'backend/venv/Scripts/python.exe' backend/qa/analytics_phase2_browser_server.py
# Start Vite on 127.0.0.1:5179, proxying /api to 127.0.0.1:18017.
& 'backend/venv/Scripts/python.exe' qa/application_analytics_phase2_check.py
```

Restart the fixture server before rerunning the check. Both fixture creation and the browser check assert zero initial analytics events. Disposable database/media and account metadata live under ignored `backend/.qa-temp`; credentials and tokens are absent from the evidence files.

The clean run passed:

| Journey | Persisted business result | Observed feature actions |
| --- | --- | --- |
| Contractor opens Measurements, follows New quotation, selects measured areas/materials/rate and saves draft | Quotation 2, DRAFT, HTTP 201 | measurement_opened, quotation_created, draft_saved |
| Freelance painter browses jobs, opens details and applies | Application 1, APPLIED, HTTP 201 | job_browsed, job_details_opened, job_applied |
| Customer opens shared property and reloads it | Property 1, secondary VIEW_ONLY contact; measurements/contact management denied | shared_property_opened once in each of two distinct visits |
| Employee opens Attendance and marks present at an assigned site | Attendance 1, PRESENT/PENDING, HTTP 201 | attendance_opened, check_in_submitted |

The employee account remains PAINTER. The server derives EMPLOYEE for its analytics events from the active IN_HOUSE membership. The check-in is pending contractor approval and does not establish approved wages.

The final run after restarting with the completed backend passed at 14:44 IST. Admin API assertions covered all four individual timelines, chronology pagination, session/device/module scoping, account versus observed role and real workflow transitions. Both report and behavior endpoints returned 403 to all four non-admin accounts. Admin UI searches displayed Session timeline and Engagement by screen for all four accounts. Ten observed ingestion responses were all HTTP 201. The database snapshot contained 99 real browser events: contractor 34, painter 23, customer 24, employee 18. No uncaught browser errors occurred. Captured ingestion payloads excluded the synthetic credentials, mobile numbers, property/form text and application message.

`result.json` contains the report evidence and safe canonical timelines. Screenshots capture each business journey and the four admin timelines. Desktop screenshots were visually inspected; broader responsive, empty/error/filter/export accessibility checks are separate from this journey check.

Existing supported routes are `/properties/:id/measurements`, `/jobs`, `/customer-properties/:id` and `/in-house-applicators`; literal Job Discovery and Attendance URL paths are not implemented. The checks use the existing equivalents.
