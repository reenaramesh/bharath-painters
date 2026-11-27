# Quotation service entry simplification ? 12 October 2026

Implemented directly on main. No deployment or regular Git staging.

## Changes

- `frontend/src/pages/QuotationBuilder.jsx`: removed Add door area and Add window area shortcuts and their now-unused handler. Add services remains available for door/window work. Removed Service and Colour selectors from the shared service/rate popup in Create and Edit, including lump-sum, measured and mixed quotations. Removed the obsolete lumpSum popup prop. Kept Service / Product Category, product/type, brand, description, room, quantity, unit, coats and rate.
- `backend/qa/quotation_service_entry_verification.py`: isolated Playwright audit covering grouped general services, measured/lump-sum creation, existing Draft editing, final-stage additional services and preserved saved values.
- `backend/qa/lumpsum_fields_verification.py`: updated previous opt-in field-visibility expectation to the requested simplified editor.

Existing saved Service and Colour values are retained in state and save payloads. Browser PATCH tests verified both values, quantities and rates remain unchanged after saving both legacy measured and lump-sum Drafts. Existing measured door/window surfaces and grouping remain available. No backend models, API contracts, permissions, pricing logic or migrations changed in this task. Other earlier uncommitted application changes remain intact.

## Executed verification

- Frontend focused tests: 34 passed, 0 failed (unified quotation, recovery, grouping, pricing and discounts).
- Frontend build: passed, 17.76 seconds.
- Scoped oxlint and Git whitespace check: passed.
- Native Python Playwright/Django isolated browser test: passed, 38.494 seconds. Real Draft PATCH responses were 200; persisted hidden values were checked in the isolated test database.
- Viewports: 360, 390, 430, 768 and 1440px. 40 screenshots captured; no page exceptions or page horizontal overflow. Representative mobile, tablet and desktop screenshots inspected.
- Original baseline reproduced the unwanted door/window button. Expanded test initially used exact label/text locators incompatible with category labels containing select options; corrected locators, then reran successfully.

Evidence: `docs/previews/quotation-service-entry/`, plus `quotation-service-entry-browser.log`, `quotation-service-entry-frontend.log`, `quotation-service-entry-build.log` in docs/previews. The older standalone lump-sum script was updated but not separately rerun; the expanded passing browser audit covers its scenarios. A full backend suite and PDF rerun were not performed for this frontend-only removal.

Checkpoint: `refs/checkpoints/quotation-service-entry-2026-10-12` at `933143bab68588b861bd440310b3f3384dd2412b` (temporary index; normal index unchanged).
