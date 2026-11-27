# Quick lead updates — implementation

Implemented in source on 24 October 2026. Tests and browser walkthroughs remain deferred at the user's request.

## User flow

On `/opportunities`, eligible active leads have an **Update** button beside Call and the three-dot menu in both desktop rows and mobile cards. Existing table columns and the customer-name display without a phone underneath are preserved.

The popup loads fresh permitted lead details before displaying editable controls. It shows the customer, enquiry, current stage and the scheduled follow-up selected for completion. Closed leads and revoked access cannot submit an update.

The main fields are:

- Outcome, using the existing choices except Won/Lost.
- An explicit next-follow-up choice: In 2 hours, Tomorrow, Choose date or No follow-up needed.
- Optional notes.

Tomorrow is 10:00 am on the next India calendar day. Date conversion uses Asia/Kolkata independently of the device timezone. New/changed submissions require future reminder times; exact retries retain the original validated date and submission identifier, including after that date passes.

More options contains contact method, reminder text and the scheduled follow-up selector. Defaults are Phone call and “Follow up with customer.” The current accessible follow-up defaults to completion; users can select another pending follow-up or keep existing follow-ups open.

Only one selected follow-up is completed. Choosing No follow-up needed creates no new reminder; it does not close the lead, remove other follow-ups or complete actual site-visit records. Existing outcome-driven progress and notifications remain authoritative. Quotation approval, work progress and financial settlement stay in their existing modules.

## Drafts, saving and refresh

Board drafts are held separately per lead in memory for the current page visit. Closing the popup, switching leads or filtering retains them; reopening refreshes permissions and pending-task information without overwriting an edited draft. Account changes clear the workspace and drafts.

The existing shared Yes/No navigation guard protects leaving the page. An optional pathname scope now permits query/filter navigation and browser history within the page because these do not discard drafts. Existing guard users retain their default behavior, and reload/tab-close still uses the browser-controlled warning.

Each payload has a stable creation key reused for exact retries. A changed payload gets a different key when submitted. A synchronous busy flag prevents duplicate submissions. Once a POST is accepted, its draft is cleared and cannot become retryable because a later refresh fails.

The board refreshes the lead list and action counts independently, preserving filters and scroll. Failed refreshes provide Retry refresh without repeating the POST. Focus returns to the opener where possible, with a list-heading fallback when a refreshed row disappears.

The same popup is used from lead detail, including `?action=follow-up`. Closing retains its draft and repeat updates remain available after a successful save. Account/lead keys and request versions ignore stale loads and save responses.

## API compatibility and local runtime

- Reuses `GET /quotations/leads/{id}/` and `POST /quotations/leads/{id}/follow-ups/`, with existing fields and response keys.
- No database migration or historical rewrite.
- Added a narrow server check returning HTTP 409 with a `detail` message when a different submission tries to complete an already-completed task. Existing keyed retries are resolved before this check, and employee task visibility is enforced first.
- Contractor ownership, current employee membership, customer restrictions and performer attribution remain enforced by the existing access policy.
- Restarted the backend on port 8000 with `--noreload --skip-checks`; frontend port 5173 remains running.

## Source review and deferred verification

Source reviews covered the shared form, board integration, permission checks, selected-task completion, exact retries, repeated detail updates, draft retention, navigation scoping and asynchronous account/lead changes. Findings were repaired in source. No visual validation or passing test result is claimed.

Added unrun regression sources for India date boundaries/current-task defaults, scoped navigation and backend optional-notes/selected-task/retry/stale-completion behavior.

No tests, lint, build, type/parser checks, HTTP workflow checks or browser walkthroughs ran in this batch. Server restart and port inspection were runtime operations.

The combined round should verify:

1. Outcome and next-step validation, optional notes, India-time conversion, midnight/month/year boundaries and custom future dates.
2. Selected-only completion, keeping tasks open, No follow-up needed, untouched other tasks/site visits and stale-task 409.
3. Response loss/exact retries, edited payloads/new keys, double clicks and accepted saves followed by failed list/count/detail refreshes.
4. Drafts across popup close/reopen, different leads, filters and browser query history; Yes/No/Escape and real navigation cancellation.
5. Deep-linked detail updates repeated during/after refresh, account switching and stale GET/POST responses.
6. Two-contractor isolation, employee assignment/removal, restricted customers, closed leads and completed unpaid work.
7. Keyboard focus, saving/error states and layouts at 360, 390, 768 and 1440px.
