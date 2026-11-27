# Customer detail UI repairs

Reviewed the actual `/customers/49` page and a real contractor-owned lead's activity timeline. Preserved the application's purple theme and existing customer identity and contact records.

## Repairs

| Location | Finding | Change |
| --- | --- | --- |
| Lead activity timeline | Screenshot showed an incorrectly encoded text arrow. The old stage-history layout is no longer in the current source; stored history had no corrupt text. | Render structured stage transitions and work date ranges with SVG ArrowRight icons, including accessible “to” text. |
| Customer mobile header | Customer status expanded to fill the available width and actions wrapped unevenly. | Keep the badge compact and arrange actions in two columns, with Add follow-up spanning the first row. Payment history uses a secondary style. |
| Add follow-up | Focus stayed on the background page. | Use the shared native dialog with focus containment, Escape handling, focus restoration and viewport-constrained scrolling. |
| Customer editing | Save errors appeared behind the open dialog; GSTIN was omitted from the update payload. | Pass errors into the editor and include changed GSTIN in the existing update request. |
| Follow-up timeline | Completed records were removed, hiding activity history. Desktop/mobile used different sorting; next action and due time were missing. | Retain completed and pending records, consistently sort recent activity, show status, next action, recorded/due/completion dates and available completion actions. |
| Follow-up dates | Form timestamps depended on the device timezone. | Interpret entered dates as India time and submit explicit UTC timestamps; display dates in Asia/Kolkata. |
| Call history | Failed requests silently appeared as an empty history. | Show loading/error states and a retry button. Keep existing rows during refresh. |
| Customer Leads link | Link opened a general lead list; customer query parameter was ignored. | Apply the customer filter to list and summary requests and preserve it when changing queues. Provide an explicit Show all customers action. |
| Background requests | A late response could populate a newly selected customer's screen. | Ignore outdated customer and call-history responses; preserve the existing page during refresh. |

## Verification

Native Python Playwright script: `qa/customer_detail_ui_check.py --verify`.

- Actual customer page at 1440, 768, 390 and 360px, including collapsed/expanded summaries and follow-up dialog.
- No horizontal overflow, invalid dates, garbled text or uncaught errors in the reviewed screens.
- Axe WCAG A/AA checks on the customer main content and follow-up dialog; keyboard Tab containment and Escape dismissal.
- Real lead stage transitions at desktop/mobile use SVG arrows.
- Isolated browser response fixtures verify completed history, pending due dates, retained edit/follow-up input after server errors, GSTIN submission, India-time conversion, customer-filter persistence and call-history recovery.
- Frontend typecheck, targeted lint, eight contract tests and production build.

The initial keyboard regression failed because the dialog did not contain focus; the initial GSTIN regression failed because the field was absent from the request. Evidence and before/after screenshots are in `output/customer-detail-review/`. The production-data browser routes allow read methods only; form error tests use local intercepted responses and do not modify customer records. No backend or database changes were needed.
