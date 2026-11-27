# Compact lead detail — 22 October 2026

## Presentation

The lead detail route now uses one shared compact presentation for contractor and employee views. Its header shows customer name, requested service, phone, stage and reference, followed by the assigned owner. Contractor customer access is available through the customer name; employees see plain text. Change owner, editing and enquiry-status controls are available only with the existing management capability.

Overview is the default tab. It contains a single next-action card, requirement text only when present, and collapsed Lead details for supporting metadata. Long requirements use Read more. The full eight-step journey is behind View progress. Empty record groups and repetitive missing-value messages are omitted. Completed-but-unsettled work retains an alert above all tabs; employees see no payment amounts or financial links.

Activity displays newest events first, ten at a time, with Show more. Existing follow-up actor names are shown; historical/system events without actor information in the existing API are not assigned an invented author. Linked records groups existing visits, property/area calculations, quotations, schedules and payments into compact rows, with relevant contractor creation actions. Employee quotation references/statuses remain read-only.

The tabs support Left/Right/Home/End keys, roving focus and labelled panels. Mobile styles stack the overview and keep tab labels within the page width. The More action list and progress dialog use responsive positioning/layout. Shared native app dialogs provide focus trapping, Escape handling, scroll locking and opener focus restoration.

## Drafts and refresh

Follow-up, edit, assignment and status form components stay mounted for the current lead visit while their dialogs are closed. Typed drafts therefore survive dismissal and tab changes. Follow-up retry keys are retained until a successful submission. Untouched edit fields follow refreshed server data; dirty edit drafts are preserved.

`?action=follow-up` selects Overview and opens the follow-up dialog. Closing removes only that action parameter, preserving other current query parameters. Successful writes display confirmation and refresh the lead. Transient refresh failures retain the visible record and drafts with a retry warning; 401/403/404 clears the record. Resources are keyed by route ID, and unmounted/stale response and save-completion guards prevent an old lead from replacing or navigating away from a newer route.

No backend, API, database, permission or workflow changes were made in this batch. The existing lead/painter/customer isolation remains enforced by the backend; the UI also explicitly gates contractor fields and routes and forces employee primary actions to local lead follow-up/history.

## Deferred verification

**No tests, lint, type checks, builds or browser walkthroughs were run**, at the user's request. Source-only UI and permission reviews completed; they do not constitute runtime or visual verification. The existing native Playwright lead walkthrough was updated for the customer heading, tabs, follow-up dialog/draft retention and linked-record actions, but was not executed.

Combined verification round:

- Lead 11 at Site visit with one visit, no quotation and no requirement text: compact overview, no empty requirement/quotation cards, correct existing visit action.
- Quotation-stage, accepted/scheduled, in-progress, completed unpaid/uninvoiced, settled, Lost and Cancelled leads: authoritative next action, visible unpaid alert and correct status controls.
- Contractor and assigned employee: permitted controls only; no employee property/customer/quotation-edit/finance links, private notes or amounts; revocation clears the screen.
- Each form: type, close by button/Escape, switch tabs, reopen, retry a failure, save once and confirm refreshed data; leaving the route resets drafts. Preserve idempotency and prevent late saves/reads from changing a new route.
- Follow-up deep links, browser Back during a pending save, close-query preservation, transient refresh failure and forbidden/not-found responses.
- Activity ordering, actor labels when available, ten-row increments, empty records and quotation versions.
- At 360, 390, 768 and 1440px: no horizontal overflow, readable tabs, More positioning, dialogs, keyboard navigation/focus return and retained drafts.
