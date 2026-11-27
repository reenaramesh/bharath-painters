# Customer follow-up finder and calendar filters

Implementation batch: 24 October 2026. Tests and browser verification are deferred at the user's request.

## Tasks workspace

`/tasks` now has Scheduled follow-ups and Find customers views, each retaining its search, calendar selection and pagination during the current account's page visit. Scheduled follow-ups defaults to the Today due group; its independent calendar period defaults to All dates. Overdue, Upcoming and All follow-ups remain available. Changing a calendar field clears the due-group restriction; selecting a due group returns the date basis to Next follow-up / All dates. Today classification uses India calendar days and updates at India midnight or window focus.

Find customers defaults to Last contact attempt / All dates. It includes permitted customers without reminders or activity, with All customers, Active requirements and Services provided groups. Each candidate appears once regardless of its number of leads, properties or reminders. Existing scheduled tasks remain separate rows. Existing SITE_VISIT task exclusion is retained because actual visits have their dedicated scheduling screen.

Compact desktop rows and mobile cards show customer/requirement, last contact attempt and outcome, latest service, next follow-up and actions. Existing reminder counts and dates are visible before adding another reminder. Notes expand when present rather than showing empty placeholders. Disabled or restricted historical tasks have no follow-up/project-creation actions.

## Calendars and history evidence

Date type can be Next follow-up, Last contact attempt or Latest service provided. Day, Monday–Sunday Week, Month, Year and Custom range use inclusive India calendar dates. All dates includes missing dates; No date recorded selects only missing values for the chosen field. Invalid or reversed ranges show an editable error and do not send an invalid finder request. Dates are never interpreted using the device timezone.

Last contact attempt uses the contractor's captured calls, including missed/rejected/unknown calls, actual logged communication outcomes and completed communication tasks. An undated general communication entry with a note also represents a recorded contact. Private NOTE entries, opening tel/WhatsApp links and creating future reminders without contact outcomes do not advance the date. Latest contact is filtered by the latest summarized date, rather than any older event in its history.

Services provided derives from the contractor's completed schedules and permitted saved work history. Completion/work dates are used; created_at is never substituted. Completed work remains service history when unpaid. Undated completed work is shown as Date not recorded, rather than receiving an invented date. Service labels use the saved quotation item snapshots when available. Only the latest dated service is used for date filtering; undated service records remain available through All dates / No date recorded when no dated service is present.

## Actions, drafts and refreshes

Scheduled tasks retain Call, Move and Done. Add follow-up loads fresh customer access, shows existing reminders and reuses the explicit General customer follow-up / eligible lead chooser. General and per-lead drafts are held separately for the page visit; selecting a lead opens the existing quick-update dialog with its selected-task completion and retry identifiers. General follow-ups remain customer-level records and do not complete another pending reminder automatically.

Move loads the current task before showing its editable fields. An edited retained draft keeps its original baseline, and only changed fields are submitted, so changing a due date does not overwrite unrelated newer notes. Shortcuts use two hours from now and tomorrow at 10:00 am India time. A Move arriving after completion returns 409 rather than silently reopening the task; explicit API reopening remains possible through its existing completion field. Repeated unchanged PATCH requests do not change history or completion timestamps.

New requirement links to `/opportunities/new?customer={id}&from=tasks`. The existing form validates the linked customer, preselects it and checks active enquiries before permitting a separate requirement. Existing-customer source information is preserved. Available legacy-owned contacts are supported alongside connected contacts. The return link is fixed to `/tasks`, never an arbitrary URL.

Navigation uses the shared Yes/No draft guard. Closing a dialog, changing views or filters retains drafts; account changes discard account-scoped resources. Request generations reject obsolete responses. Once a save is accepted its draft is cleared; later refresh failures expose Retry refresh and never repeat the saved POST. Finder pages clamp/refetch when a save reduces the number of results. Shared dialogs return focus, with a results-heading fallback when a saved row disappears.

## APIs and privacy

Added contractor-only `GET /quotations/customers/follow-up-candidates/` with `search`, `category=all|requirements|serviced`, `date_type=next_follow_up|last_contact|last_service`, `date_from`, `date_to`, `missing_date=1`, `page`, and `page_size` (default 25, maximum 100). Response is `{count, page, page_size, results}`. Filters apply before page slicing. Missing-date selection takes precedence over date bounds.

Existing task list/PATCH routes retain their envelope and keys, with additive linked-lead, requirement, last-contact, service, pending-count and can_follow_up context. Each task retains its own due date; the candidate's next_follow_up is the customer's earliest pending reminder. Context is assembled through a fixed set of contractor-scoped batch queries, without per-customer browser requests. Filtering/pagination currently follows batch assembly, so server memory grows with the contractor's customer/activity history.

Names and phone numbers use contractor-saved details, including intentional blanks. Candidate access excludes blocked, disconnected, pending, cancelled and disabled contacts. Historical task records retain their original ownership while unavailable actions are disabled. Service/lead/history links are checked against the same customer and issuing contractor. Writes recheck current access under locks, with lead before customer before task ordering for linked tasks. New lead saving also checks current restrictions rather than relying on earlier selection.

No migration, historical rewrite, account merging, automatic reminder generation, automatic messages or external lead integration was introduced. The local backend was restarted on port 8000 with `--noreload --skip-checks`; the frontend remains running on port 5173.

## Source review and deferred verification

Source reviews covered permissions, local contact projection, history evidence, API/UI contracts, calendar boundaries, legacy customer preselection, stale requests, draft guards, accepted-save refresh handling and lock ordering. Findings repaired include stale Move defaults, unused calendar copy, finder page overflow, stale completion races and a legacy preselection restriction mismatch.

Added UNRUN regression sources in `backend/quotations/test_followup_finder.py` and `frontend/src/components/tasks/task-calendar.test.mjs`. No tests, lint, builds, type/parser checks, HTTP workflow checks or browser walkthroughs were run in this batch. No verified visual rendering or passing tests are claimed. Server startup/restart and port inspection are operational actions only.

The combined round must exercise customers with no history/reminders, multiple leads/properties/tasks, unsuccessful attempts, private notes, undated/completed/unpaid services, duplicate saves, same-payload retries, completed-task Move conflicts and concurrent task/lead/employee updates. Verify India midnight/leap/month/year/week boundaries, inclusive custom ranges, missing dates, pagination after mutation, keyboard/dialog focus, drafts/account switching, failed saves/refreshes and two-contractor/employee isolation. Confirm customer, task and lead screens show the same saved follow-ups at 360, 390, 768 and 1440px.
