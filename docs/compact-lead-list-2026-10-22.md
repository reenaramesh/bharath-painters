# Compact lead list — 22 October 2026

## Implemented presentation

The latest user-selected column order is Created date, Customer name, Enquiry, Assigned, Status, Next follow-up, and Actions. Actions contains the three-dot disclosure and a Call control when a phone is available. The former large next-action buttons and per-row More details disclosure are removed. The authoritative next-action destination remains available in the contractor's menu.

The results header places the lead count beside the category title. Dates explicitly use India time. Created date comes from `created_at`; Next follow-up comes from `next_follow_up`, rather than using a site-visit date as a follow-up. Closed records show no pending follow-up. Overdue follow-ups and other overdue actions remain labelled; completed-unpaid work retains its payment/invoice status.

At a results-panel content width of 760px or more, the seven-column table uses compact padding and chronological timestamp sort values. Smaller panels use compact cards with the same information and controls. Existing search, employee/customer filters, right-side action categories, counts, errors and empty states remain in place. Shared detail-page buttons are unaffected by the scoped list styles.

## Menu and existing workflows

Contractor controls use the existing capability flags. The menu offers View lead, the relevant business-record action, Record follow-up, Edit lead, Change assigned person, Update status/Reopen, and Cancel enquiry where applicable. Employee controls contain only View lead and permitted follow-up; employee cards retain their assigned person and issuing business information.

The existing detail route now understands `action=edit`, `assignment`, `status`, and `cancel`, as well as the existing `follow-up`. These open the existing shared dialogs after loading the authorized record. Unsupported actions and actions outside the viewer's capabilities do not open controls. Closing a dialog removes only its recognized action query parameter, preserving other parameters and existing draft retention.

The user selected **Cancel and keep history**. Cancel enquiry opens a confirmation with a required reason; it uses the existing status PATCH and preserves record IDs, linked records and activity. Accepted/in-progress/completed work continues to use the quotation/work workflow, with no manual cancellation control added. No permanent-delete route, backend permission, schema or workflow change was introduced.

## Verification deferred

No tests, lint, type checks, builds or browser walkthroughs were run in this batch, as requested. Source inspection does not establish runtime or visual correctness. The existing disposable Playwright walkthrough's first list selector was updated to support either responsive presentation; it was not executed.

During the combined round, check:

- Created date and actual follow-up date, chronological sorting, missing dates/phones, overdue visits versus overdue follow-ups, and closed/payment-pending records.
- All lead categories, search and owner/customer filters; unchanged action counts and authoritative business-record destinations.
- Contractor versus employee menus, direct dialog links, revoked access, and unsupported action query strings.
- Edit/owner/follow-up/status dialogs, cancellation confirmation/reason/history, draft retention, retry states and query preservation.
- Table/card transitions and long names/services at 360, 390, 768 and 1440px; 44px touch targets, keyboard disclosure/links, Escape/outside dismissal, focus return and no clipped menus or page overflow.
