# Service Master terminology audit — 10 October 2026

## Result

Display terminology updated to **Service / Product Category**, **Service / Product Type** and **Description**. This includes singular/plural variants previously shown as Type of service, Product Types and Product description. Shared frontend display constants keep the wording consistent. Dropdown values, master identifiers, data relationships, API keys, quotation calculations and production records were not changed. No migrations, deployment or historical document updates.

Requested `$module-audit` and `$bharath-safe-coding` skills were not installed in the available skill locations. Installed Bharath premium UI and native Playwright testing instructions were used.

## Dependency inventory

| Module | Actual dependency | Disposition |
| --- | --- | --- |
| Master Data | ServiceCategory, PaintType, WorkDescription; category-linked product/description filters; CRUD, import, ordering | Section names, name fields, category selector, tables, search and feedback updated; endpoint and section identifiers unchanged |
| Quotation create/edit | `service_category`, `paint_type`, `description`; saved measurement grouping, manual builder, special walls and legacy edit controls | Matching headings, labels, validation text, descriptions and suggestions updated |
| Quotation detail/customer portal | Saved line descriptions and category/product snapshots | Matching visible headings and item dialogs updated; snapshot data unchanged |
| Measurements | Rooms/surfaces and measurement versions feed grouped quotation workspace | Geometry, versions, selections and APIs unchanged; downstream category/description fields updated |
| Contractor Work Orders | Saved quotation items feed private pricing and recipient-safe scopes | Pricing view already shows saved material/service names rather than the old master headings; no replacement needed. Project scope category and WorkDescription selector updated |
| Internal work assignments | PainterAssignments consumes saved work-scope service/material/description values | No matching obsolete master labels; no changes |
| Contractor/customer profiles | ProviderProfile groups WorkDescription records by category as professional sub-service claims; Customers consumes ServiceType records | Professional identity/trade/claim wording has different meaning and remains unchanged |
| CRM/leads | Customer service interests; independent lead pipeline statuses | No matching obsolete master headings; statuses and filters unchanged |
| Jobs/schedules | Saved work scopes and quotation references | No matching obsolete master headings; no changes |
| Invoices | Category/product/description master suggestions and item headings | Matching labels updated; billing calculations unchanged |
| PDF templates | Active quotation PDF uses professional_pdf; pdf_utils delegates to it | Draft category header updated with a wrapping Paragraph; Draft description heading updated. Issued quotations retain existing PDF headings on regeneration. Invoice/measurement/work-order PDF headings already use Description or context-specific work wording |
| Translation infrastructure | Source-owned display copy transform, shared system sources, PDF label allowlist | Explicit display constants recognized without translating saved data or API values; new phrases registered. Old source entries retained for legacy copy |
| Native mobile app | Separate `mobile/` sources inspected for requested phrases | No matching phrases; untouched |

Unused standalone quotation-grouping preview sources and the superseded quotation PDF definition retain legacy text; they are not the live application routes/generator. Archived documents and earlier audit reports were not rewritten.

`service_type` is a separate ServiceType entity from `paint_type` (the requested Service / Product Type). Its Service/Service type labels, profile trades and sub-service claims were not mechanically renamed.

## Exact files changed for this task

Production frontend:

- `frontend/src/utils/serviceMasterLabels.js` (new display constants)
- `frontend/src/pages/MasterServices.jsx`
- `frontend/src/pages/QuotationBuilder.jsx`
- `frontend/src/pages/QuotationEdit.jsx`
- `frontend/src/pages/QuotationDetail.jsx`
- `frontend/src/pages/CustomerQuotation.jsx`
- `frontend/src/pages/ManualQuotationBuilder.jsx`
- `frontend/src/pages/Invoices.jsx`
- `frontend/src/components/GroupedQuotationWorkspace.jsx` (terminology changes only on top of existing workspace changes)
- `frontend/src/components/SpecialWallSheet.jsx`
- `frontend/src/components/ProjectScopesPanel.jsx`

Backend/shared infrastructure:

- `backend/quotations/master_import.py` (error wording only; CSV header aliases unchanged)
- `backend/quotations/serializers.py` (validation message only)
- `backend/quotations/professional_pdf.py` (Draft headings only)
- `backend/quotations/pdf_script.py` (new localized label allowlist entries)
- `shared/transliteration/system-sources.json`
- `tools/transliteration/ui-plugin.mjs` (recognize the specific display-only constants)

Tests/report:

- `backend/quotations/test_master_terminology.py` (new)
- `frontend/src/utils/groupedQuotation.integration.test.mjs` (expected visible label updated; earlier unrelated edits preserved)
- `tools/transliteration/test-ui.mjs` (constant translation and saved-value protection assertions)
- This report

Ignored browser runner: `backend/.qa-temp/service_master_check.py`. Evidence: `docs/previews/service-master-terminology/`.

## Executed verification

| Check | Result |
| --- | --- |
| Backend: `manage.py test quotations.test_master_terminology quotations.tests.AdminDefaultMasterDataTests quotations.test_grouped_specifications quotations.test_identity_snapshot outsourcing.test_pricing --noinput` | 27 passed; isolated test database, normal migrations |
| Frontend: groupedQuotation.integration, groupedQuotationDraft.integration, workOrderPricing and quotationPricing node test files | 14 passed |
| Translation: `node tools/transliteration/test-ui.mjs` | Passed; display constants, protected saved values, interpolation and live language switching |
| Targeted oxlint | Passed |
| Production Vite build | Passed |
| `git diff --check` | Passed; Git CRLF normalization notices only |
| Native Playwright against isolated Django LiveServer | Passed: create/edit/reopen all three master sections; product default price remains 12.50; saved measurements load; category keeps its master ID; product and Description controls accept selection |
| Responsive checks | 360, 390, 430, 768 and 1440px: all three sections, 15 screenshots; document width equals viewport, no page overflow; no uncaught browser errors |
| PDF regression | Draft new category label and issued legacy label extracted from generated PDFs; saved relationships/totals unchanged |

Initial lint found a malformed JSX placeholder expression introduced during replacement; fixed before the passing checks. Initial node test import resolution needed an explicit `.js` extension; corrected. Two browser runs used overly strict exact label selectors on labels containing select options; corrected selectors and final browser run passed. No outstanding failures in the executed suites.

## Limits and remaining verification

Browser screenshots cover Service Master create/edit layouts and the connected measurement selection controls. Work Order permissions/pricing and quotation restoration were verified through regressions, not a new complete browser Work Order submission. Full repository tests, live production accounts, native mobile runtime, human-reviewed translations and localized Draft PDF layout were not exercised.

Existing tablet global header search/language overlap is visible at 768px; it predates this label work and lies outside the Service Master content area. The renamed master content fits at all checked widths. No unrelated header redesign was made.
