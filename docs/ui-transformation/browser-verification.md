# Browser verification — premium frontend

Verification uses native Python Playwright against Vite at `127.0.0.1:5181`.
`qa/premium_ui_check.py` installs context-wide request interception before App
navigation. Only URL paths starting `/api/` are fixtures; Vite source requests
such as `/src/api/client.js` remain intact. Business mutations receive a blocked
fixture response. No real login, Django request, database write, push, or deployment
is part of this verification. Records in screenshots are synthetic and labelled.

## Completed focused baseline

Command: `backend/venv/Scripts/python.exe qa/premium_ui_check.py --focused-only --require-premium`

Result: **PASS — 96 responsive checks, zero geometry failures, zero uncaught page
errors, zero unknown fixture endpoints**. Evidence: `qa/premium-ui/focused-baseline.json`.

- Contractor, administrator, customer, freelance painter, in-house employee,
  and support dashboards at 360, 390, 430, 768, 1024, and 1440 CSS pixels.
- Login, registration, customer registration, forgotten password and email
  verification screens at those same six widths.
- Customer/property directories, quotation creation, schedules, revenue,
  settings, employee attendance/earnings, customer quotations/property details,
  billing, support tickets and administrator analytics at 390 and 1440 pixels.
- Customer dialog at mobile/desktop sizes; analytics empty state and populated
  synthetic session timeline; controlled contractor loading, error and retry.
- Reduced-motion browser contexts throughout. Screenshot capture disables
  animation and hides the caret.

The first cold-server attempt timed out while Vite prepared dependencies. A
subsequent harness revision waits for both lazy route content and page loading
states to finish; loading-only screenshots are not accepted as route coverage.

## Full-route run

Command: `backend/venv/Scripts/python.exe qa/premium_ui_check.py --require-premium`

Result: **PASS_WITH_FIXTURE_LIMITATIONS**. Evidence: `qa/premium-ui/results.json`.
There are 100 focused responsive checks, zero geometry failures, eight interaction
assertions and zero uncaught page errors. All 100 production route patterns were
attempted at 390 pixels: 69 rendered, six redirected (including the wildcard),
and 25 were fixture-limited. Four development-only routes were excluded. None of
the route attempts produced page-wide horizontal overflow or offscreen controls
outside deliberately scrollable containers.

The eight interactions cover the mobile drawer opening and Escape dismissal in
six roles, the customer dialog opening/Escape, and Support operation dialog Tab
containment, Escape and focus restoration. No Support operation was submitted.

The 25 limited routes are explicitly identified with endpoint names in the JSON.
They include token invitation/activation pages, profile/contact/project endpoints,
call inbox, customer finance/invoices, seeking workers, employee overtime settings,
package details, service master, contractor connections and work-order details.
Some rendered partial or empty UI; these are **not** counted as fully verified
journeys. Route smoke verifies one authorized fixture role per route pattern; it
does not demonstrate live customer journeys, production data correctness or every
role/route permission combination. The full run's `/chat` representative redirected
to the dashboard; actual Chat coverage uses `/messages` in the supplement below.

## Source-current supplements

`qa/premium_ui_supplement.py` verifies the actual populated Messages route with a
synthetic conversation and multiline unsent draft at six widths, the customer
payment currency layout at 360/390/430/1440, and custom Appearance colors via a
browser event (no preference API mutation). It also checks administrator Last
activity timestamp/null display and the isolated SearchableSelect production
component. Final supplement result is recorded separately in `supplement.json`.

Command: `backend/venv/Scripts/python.exe qa/premium_ui_supplement.py`

Result: **PASS — 16 responsive checks, zero geometry failures and zero page
errors**. Last activity in all three administrator directories displays the
synthetic `2026-10-29T04:30:00Z` as `29 Oct 2026, 10:00:00 am IST`; null displays
`No recorded activity`. Each directory has 390/1440 screenshots. The last-activity
columns remain available through the table's horizontal scrolling on a phone.

Messages has no global quick-action FAB; the focused composer and Send button fit
inside the viewport at all six widths. Currency values fit one line at
360/390/430/1440. Appearance's custom primary color changes both the primary
directory button and active sidebar entry to `rgb(36, 91, 117)` and a fresh
navigation restores the default fixture theme. SearchableSelect ArrowDown,
active-descendant semantics, Enter selection, Escape and Tab dismissal pass in
an isolated DEV fixture using the production component. The supplement records
one unrelated missing contractor-connections fixture, not a backend request.

The final supplement contains ten recorded interaction/semantic checks. Both
Python harnesses pass `py_compile`. Two additional full-page populated analytics
timeline screenshots at 390/1440 were captured and visually inspected after the
run, with no page errors. There are 52 PNG evidence files in the output directory.

## Evidence and review scope

Screenshots are in `qa/premium-ui/`, including desktop/mobile screenshots of each
role and authentication screen. Visually reviewed all six populated role surfaces
at desktop and mobile sizes, login, registration, forgotten password, the Support
operation dialog, and populated Chat. Screenshot review found and prompted fixes
for wrapping customer payment amounts and the global quick-action button covering
Chat's Send button. Source-current recaptures verify those fixes separately.
The mobile data table and quick-action rows intentionally scroll inside their
containers. Screenshot review does not establish screen-reader compatibility or
complete WCAG conformance.
