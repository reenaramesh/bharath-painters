# Combined Property Measurements Implementation Plan

**Goal:** Keep interior/exterior measurements under one reference and select either area in quotation items.

**Architecture:** Reuse PropertyMeasurement and surface work_area. Add an atomic, contractor-scoped combine operation for editable records and additive serializer totals. Continue the current record from property and quotation actions; retain explicit revisions.

**Tech stack:** Django REST Framework, React, Vite, Python Playwright.

- [x] Add API regression tests in backend/quotations/test_combined_measurements.py for mixed areas, deductions, combine, ownership, invalid IDs and quotation references; run to confirm missing behavior.
- [x] Add area totals in backend/quotations/serializers.py and combine endpoint in backend/quotations/views.py and urls.py. Reject any submitted or quotation-linked record before mutation.
- [x] Add selection and combine action, continuation action and area totals in frontend/src/pages/PropertyDetail.jsx.
- [x] Change frontend/src/pages/QuotationBuilder.jsx measurement shortcut to continue selected measurements; remove exterior-only validation for grouped quotations. Keep existing per-item area choice. Initialize customer/property from the measurement quotation link; recovered drafts and saved quotations retain precedence.
- [x] Run targeted API and painting-item regressions, frontend build/lint, and responsive browser checks using isolated QA data. Review diffs and document results.

## Verification

- Feature API regressions: 7 passed. Property API plus the initial 5 feature regressions: 28 passed.
- Node continuation, painting-item, grouped-draft and unified quotation regressions: 19 passed.
- Production Vite build and targeted oxlint passed. Build emits plugin timing diagnostics; no build failure.
- Native Python Playwright localhost QA passed at 360, 390, 430, 768 and 1440px: no horizontal overflow, combine persisted one reference with 190 sqft, continuation retained its ID, the quotation link preselected customer/property/measurement, interior/exterior items retained 90/100 sqft, and Save draft persisted both under the same measurement. Temporary QA records removed.
- Screenshots in qa/combined-measurements include separate/combined property states and both quotation items. Desktop and mobile screenshots inspected; corrected inherited mobile header flex-basis to avoid excess space.
- Django check has only the existing development email-backend warning. No schema migration required. Deployment and customer submission were outside the verification scope.
