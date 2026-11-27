# Room section changes through Edit

## Localhost failure reproduced and resolved

After the user confirmed localhost, an isolated authenticated test went through the actual Vite `/api` proxy and running port-8000 backend. Before restart, GET and PATCH responses omitted `painting_area`, and a submitted Interior value remained Other in the database. Two duplicate runserver instances were present on the local backend port. Process start timestamps alone had not identified the stale loaded model.

Both duplicate workspace backend instances were stopped and replaced with one current runserver with code reloading enabled. Repeating the exact live test passed: initial Other, PATCH response Interior, fresh GET Interior, and database Interior. All isolated QA user/master records were removed; existing user room assignments were not changed. Script: `qa/room_section_live_api_check.py`.

The inline section selectors beside master-list entries were removed as requested. Section is edited only in the Add/Edit form; master cards and tables show a text label.

The Edit save now verifies that the returned `painting_area` matches the selected value before closing the form. An old or incompatible backend returning Other leaves the form and pending choice intact with an explicit error. A successful save switches the room-master filter to the saved section and reloads the list. This makes the updated entry visible in its correct group.

Add Room fetches the latest room master whenever it opens, so its dependent room list reflects saved section changes without relying on a previously loaded catalog. A failed refresh keeps the dialog closed and exposes a retryable error.

## Verification and limits

- Targeted Oxlint and frontend build passed.
- Actual local Area detail API PATCH and subsequent GET passed with a forced-authenticated contractor request. The section persisted to the local database. All synthetic records were rolled back, and no existing room/master data was reassigned.
- Browser fixture checks passed at 360, 390, 490, 768 and 1440px: inline selector absent, Edit save, updated section filter, source-room filtering and page overflow. The 390px case exercises an ignored-section server response, retained form state and successful retry moving an entry from Other to Interior.
- Existing field migration is applied. Actual running-server checks, beyond direct in-process view tests, now confirm that the localhost API saves and returns the new field.
- The user confirmed localhost. Hosted deployment is outside this change. Full application regression testing remains deferred.

Files: `frontend/src/pages/MasterServices.jsx`, `frontend/src/pages/MeasurementCalculator.jsx`, `qa/add_room_classification_check.py`, `qa/room_classification_persistence.py`, and the isolated painting-item preview harness.
