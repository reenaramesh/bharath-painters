# Navigation and measurement PDF clarity — 19 October 2026

## Changes

- Ordinary navigation preserves the workspace/sidebar instead of remounting it. Route failures reset through a `resetKey`; page loading and failures are contained inside the layout. Sidebar group preferences, menu search and scroll remain intact, and the active page is revealed when outside the visible menu area. Notification polling no longer clears badges on each pathname change.
- Menu-search input text, text fill and caret are white. Placeholder text retains the existing muted navigation colour.
- Measurement PDFs group additions, deductions and reference items by room. Each row identifies the affected surface, dimensions/quantity, measured area, percentage treatment and signed applied area. Reference-only items show zero change. A linked two-sided door still deducts only one opening from its wall.
- Room and overall reconciliation tables show gross area, effective deductions, additions and an explicit net equation, for example `100 - 10 + 6 = 96 sq.ft`. When a surface would fall below zero, the existing zero-floor rule is explicitly reconciled and explained beside the table. Fractional dimensions/areas remain visible to four decimal places.

Existing stored measurements, approval rules, menu permissions, invoice/quotation calculations and PDF endpoints are unchanged. No schema migration or business-data mutation was required.

## Verification and evidence

- Frontend: 276 tests passed; the boundary recovery/state-preservation test also passed after the final boundary refactor. Type checking, lint and production build passed; existing lint warnings remain.
- Focused navigation tests cover route matching, role/employment menu visibility, healthy child-state preservation and recovery from a captured page failure.
- Actual contractor browser journey verifies sidebar DOM identity and scroll across navigation, white computed search text/text fill, retained search after selecting a destination, active-page visibility on direct entry, and phone/tablet/desktop captures at 360, 390, 430, 768 and 1440 pixels.
- All 27 focused backend/export tests passed. PDF regressions cover partial deductions, additions, ignored/reference openings, linked two-sided components, metric dimensions, fractional areas, zero floors, combined measurements and legacy-schema reads/access protection. Two additional export cases produce synthetic PDFs in an isolated PostgreSQL test database.
- Both generated PDFs were rendered and visually inspected: a three-page long-adjustment-list example and a two-page zero-floor/fractional example. No words fall outside page bounds; the final zero-floor explanation stays on the calculation's page. Evidence is under ignored `output/navigation-measurement/`, including `pdf/render-result.json`.

Browser testing used the existing web source on an owned temporary Vite server with real disposable Django APIs. It exercised contractor navigation; role visibility for other roles is covered by the navigation tests. PDF visual review used the English template. No deployment, commit or push was performed.
