# Quotation Phase 3 delivery report

Date: 10 October 2026. Project: Bharath Painters Application.

## Prerequisite verification

Phase 1 and Phase 2 were verified before Phase 3 implementation: **15 backend repair tests and 11 focused frontend tests passed**. Draft-only actions, direct edit protection, atomic saving, rollback and stale-save detection are present. No prerequisite blockers were found in those corrections. The existing historical contractor identity display failure remains separate from Draft reliability.

The requested `bharath-quotation-architect` and `bharath-quotation-engine` skills were not found among installed skill files. Existing models, master APIs, measurement specifications, atomic endpoint and quotation calculations were reused.

## Completed, failed and unverified items

| Requirement | Status | Implementation / evidence | Affected files |
|---|---|---|---|
| Saved measurements and versions | Completed | Existing saved-record loading retained; Draft editing loads the pinned record/version; source/version validation retained | `QuotationBuilder.jsx`, `QuotationEdit.jsx`, `specification_validation.py` |
| Multiple rooms/surface types in groups | Completed for room-based grouped measurements | A group can contain Walls + Ceiling or other selected measured surface types across rooms; selections persist in specification JSON | `GroupedQuotationWorkspace.jsx`, `groupedQuotation.js`, `groupedQuotationDraft.js`, `specification_validation.py` |
| Individual special/texture walls | Completed | Existing wall selection retained; allocated walls are deducted from normal wall quantities | Grouping workspace/utilities and backend validation |
| Different materials per group | Completed | Reuse existing service/product/brand masters; independent assignments and rates; regression saves distinct products for normal and special work | Grouping workspace, builder, restoration utility, `test_phase3.py` |
| Service, product, brand, unit, coats and specifications | Completed | Preserve IDs, custom values and original specifications; explicit service/unit edits now take effect; category changes clear dependent service/product choices | Grouping workspace/utilities, editor, backend serializers |
| Quantity and duplicate billing protection | Completed | Reject duplicate groups/special walls, forged quantities, missing group sources and duplicate assignments; source areas remain unchanged | `groupedQuotation.js`, `specification_validation.py`, tests |
| Individual rates | Completed | Existing line-rate editors retained; changed rates immediately update preview totals | Workspace, builders, `quotationPricing.js` |
| Percentage/fixed line and overall discounts | Completed | Select an exclusive mode; line or overall reductions are applied before GST; fixed reductions cap at the relevant gross amount | Models, migration 0115, `discounts.py`, serializers, discount controls, builders/editors |
| GST and totals | Completed | Existing GST_EXTRA / GST_INCLUDED / NO_GST rules retained; backend Decimal arithmetic and frontend integer-cent half-even rounding agree | `serializers.py`, `discounts.py`, `quotationPricing.js`, tests |
| Save and restore groups/pricing/discounts | Completed | Existing atomic Draft endpoint persists new settings; reopening restores active mode and inactive discount settings; IDs remain stable | Grouped editor, legacy editor, restoration utility, serializers |
| Preview values | Completed by automated value checks | HTML preview uses shared totals; saved detail/customer views show gross, discount and net; production PDF shows cent-accurate totals, fractional GST percentages and paise in words | Builders, detail/customer page, summary component, `professional_pdf.py`, tests |
| Historical/API compatibility | Completed for stored values; existing display discrepancy remains | Additive defaults preserve old overall-discount behavior; existing routes and gross amount/subtotal semantics retained; migration comparison confirms all pre-existing stored values unchanged | Models, migration 0115, serializers/views, PDF renderer |
| Desktop, 360px, 390px, 430px | Unverified | Browser discovery returned no connected browser; no live layout, overflow, keyboard or touch checks were executed | All affected frontend screens |
| Historical contractor snapshot regression | Failed, pre-existing | Live company identity still overrides the saved contractor snapshot; not repaired by Phase 3 | Existing `get_contractor_details` behavior and baseline test |

The multi-surface workspace operates on measured rooms. Existing exterior and lump-sum paths remain available and now use the same discount controls and pricing preview arithmetic. No new property-scoped grouping model was introduced for exterior surfaces without room references.

## Pricing and persistence policy

- `OVERALL`: existing quotation percentage/fixed discount applies to the gross subtotal. Stored line settings are inactive.
- `LINE`: calculate each line's percentage/fixed discount independently, then sum reductions. Stored overall settings are inactive.
- Gross line `amount` and quotation `subtotal` keep their existing meaning. Quotation `discount` is the effective total reduction. Read-only line `discount_amount` and `net_amount` expose the breakdown.
- Line percentages must be between 0 and 100. Fixed reductions cap at the line amount. Existing overall capping behavior is retained for API compatibility.
- Monetary calculations round to cents using the backend's half-even Decimal rule. GST is calculated after the selected discount mode's reductions.
- Saved quantities remain measurements from the selected version. Unit labels do not perform unit conversion.
- The Draft endpoint still requires `expected_updated_at`, validates ownership/references, retains IDs, and rolls back on failure. Legacy clients should use that endpoint for the same atomic/stale-save guarantees.

## Migration and historical-data verification

`0115_quotation_line_discounts.py` adds only:

1. `Quotation.discount_mode`, default `OVERALL`.
2. `QuotationItem.discount_type`, default `FIXED`.
3. `QuotationItem.discount_value`, default zero.

No new models, destructive migration, status changes, data repricing or backfill were introduced. The migration was applied to the verified **workspace-local SQLite database**, after a complete SQLite backup. Hashes and row counts over every pre-existing column of the quotation and quotation-item tables matched before and after migration.

Backup retained at `C:\Users\BHARGA~1\AppData\Local\Temp\bharath-quotation-phase3-273324d80c4a471f97bd9020da9ba93f.sqlite3`.

`makemigrations --check --dry-run` reported no additional changes. Backend changes and migration 0115 must precede the updated frontend in any later rollout. No external database was altered and no deployment occurred.

## Affected files in Phase 3

Backend:

- `backend/quotations/models.py`
- `backend/quotations/migrations/0115_quotation_line_discounts.py`
- `backend/quotations/discounts.py`
- `backend/quotations/serializers.py`
- `backend/quotations/specification_validation.py`
- `backend/quotations/professional_pdf.py`
- `backend/quotations/views.py`
- `backend/quotations/test_phase3.py`

Frontend application:

- `frontend/src/components/GroupedQuotationWorkspace.jsx`
- `frontend/src/components/GroupedQuotationDraftEditor.jsx`
- `frontend/src/components/QuotationDiscountControls.jsx`
- `frontend/src/components/QuotationLineDiscountSummary.jsx`
- `frontend/src/pages/QuotationBuilder.jsx`
- `frontend/src/pages/ManualQuotationBuilder.jsx`
- `frontend/src/pages/QuotationEdit.jsx`
- `frontend/src/pages/QuotationDetail.jsx`
- `frontend/src/pages/CustomerQuotation.jsx`
- `frontend/src/utils/groupedQuotation.js`
- `frontend/src/utils/groupedQuotationDraft.js`
- `frontend/src/utils/quotationPricing.js`

Frontend regression tests:

- `frontend/src/utils/groupedQuotationDraft.test.mjs`
- `frontend/src/utils/groupedQuotationDraft.integration.test.mjs`
- `frontend/src/utils/quotationDraftPermissions.integration.test.mjs`
- `frontend/src/utils/quotationPhase3.test.mjs`
- `frontend/src/utils/quotationPricing.test.mjs`
- `frontend/src/utils/quotationDiscountControls.integration.test.mjs`

Documentation:

- `docs/plans/2026-10-10-quotation-phase-3.md`
- `docs/quotation-phase-3-report-2026-10-10.md`

Other pre-existing workspace changes were retained. No Work Orders, CRM pipeline, invoice pricing or unrelated application module was modified. The shared PDF money formatter keeps its original default for other document types; quotations explicitly request two decimal places.

## Verified workflow and numerical examples

API tests exercise creation with real saved measurement references, groups and special walls; pricing; percentage/fixed discounts; Draft save; reopen; edit rates and discounts; save again; and the actual production PDF preview endpoint. Preview creates no lasting quotation record.

For 345 normal square feet and a separate 125-square-foot texture wall, both initially at 10 per unit:

| Case | Gross subtotal | Discount | GST | Total |
|---|---:|---:|---:|---:|
| Overall 10%, GST extra 18% | 4,700.00 | 470.00 | 761.40 | 4,991.40 |
| Line discounts: normal 10%, texture fixed 50; GST extra 18% | 4,700.00 | 395.00 | 774.90 | 5,079.90 |
| Same line discounts; GST included 18% | 4,700.00 | 395.00 | 656.69 | 4,305.00 |
| Same line discounts; no GST | 4,700.00 | 395.00 | 0.00 | 4,305.00 |
| Edited normal rate to 12 and its discount to 20%; texture remains fixed 50; GST extra 18% | 5,390.00 | 878.00 | 812.16 | 5,324.16 |
| Initial line discounts, fractional GST extra 18.50% | 4,700.00 | 395.00 | 796.42 | 5,101.42 |

Tests also cover fixed-discount caps, a five-paise half-even rounding case, exclusive mode switching, retaining custom fields, explicit unit/service changes, duplicate groups/walls, missing measured sources and rollback after validation or a late runtime failure. PDF value assertions normalize whitespace so normal wrapping of amount-in-words text does not produce a false failure.

## Executed verification

| Check | Result |
|---|---|
| Relevant frontend utilities/components | **31 passed, 0 failed** |
| Migration-enabled relevant backend suites on isolated SQLite | **60 ran: 59 passed, 1 failed** |
| New Phase 3 backend regressions | **All 8 passed** |
| Phase 1/2 backend repair regressions within that run | **All 15 passed** |
| Django test system checks | **No issues** |
| Targeted frontend lint | **Passed, no diagnostics** |
| Production frontend build | **Passed** |
| Migration model consistency check | **No changes detected** |
| Local migration integrity comparison | **Existing quotation/item values and row counts unchanged** |
| Desktop / 360px / 390px / 430px browser checks | **Unverified: no connected browser** |

Backend command, from `backend`:

```powershell
$env:DATABASE_URL='sqlite:///:memory:'
.\.qa-venv\Scripts\python.exe manage.py test quotations.test_phase3 quotations.test_draft_repair quotations.tests.QuotationApiTests quotations.test_grouped_specifications quotations.test_drafts_submission --noinput --verbosity 1
```

Frontend command, from `frontend`:

```powershell
node --test --test-isolation=none src/utils/groupedQuotation.integration.test.mjs src/utils/groupedQuotationDraft.test.mjs src/utils/groupedQuotationDraft.integration.test.mjs src/utils/quotationMeasurementTables.test.mjs src/utils/quotationDraftSave.test.mjs src/utils/draftNavigation.test.mjs src/utils/quotationDraftPermissions.integration.test.mjs src/utils/quotationPricing.test.mjs src/utils/quotationPhase3.test.mjs src/utils/quotationDiscountControls.integration.test.mjs
npm.cmd run build
```

React emitted its existing test-renderer deprecation notices. Earlier fast backend iterations used model-created test tables with migrations disabled; the final 60-test result used normal Django migrations.

The remaining failure is `QuotationApiTests.test_submitted_quotation_keeps_historical_master_and_profile_values`: expected saved company name `Quotation Contractor Co`, received live name `Changed Contractor`. This pre-existing failure was not suppressed or weakened. The full selected backend suite is **not green**.

## Remaining verification and limits

- No connected browser was available after discovery and connection troubleshooting. Desktop and all three requested mobile widths, live keyboard/touch behavior, responsive overflow and screenshots remain unverified.
- Component tests and PDF text/value checks do not establish pixel-level layout quality. PDF visual layout and language-specific rendering of the new discount annotations remain unverified.
- Actual simultaneous PostgreSQL transactions were not exercised; quote locking and stale-save protections were retained and tested on SQLite through serialized requests.
- The existing historical contractor identity display discrepancy requires separate repair. No historical data repricing was performed.
- Existing exterior/lump-sum workflows retain their existing selection model; this phase adds multi-surface grouping to the measured-room workspace rather than creating a new model for exterior surfaces without room references.

Legacy products without category links remain selectable, and grouped Draft editing forwards the existing explicit description-to-master choice. These compatibility behaviors have frontend regression coverage.
