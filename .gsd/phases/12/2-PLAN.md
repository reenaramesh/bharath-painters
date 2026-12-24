---
phase: 12
plan: 2
wave: 1
gap_closure: false
---

# Plan 12.2: Property Management Inspection & Data Summary Backend API

## Objective
Expose a single tenant-isolated backend aggregation API and CSV export for Bharath App's Property Management Inspection & Data Handling Dashboard — unifying existing `Property`, `SiteVisit`, `SiteInspectionItem`, `SiteInspectionImage`, `PropertyMeasurement`, and `Quotation` records (with zero database schema changes) so property managers and contractors can track inspection health, Owner/Tenant cost splits, trade breakdowns, evidence photos, and inspection-to-quote conversions.

## Context
Load these files for context:
- `.gsd/SPEC.md`
- `backend/quotations/models.py` (`Property`, `SiteVisit`, `SiteInspectionItem`, `SiteInspectionImage`, `QuotationItem`)
- `backend/quotations/inspection_views.py`
- `backend/quotations/urls.py`
- `backend/quotations/property_access.py`
- `backend/quotations/test_inspection_images.py`

## Tasks

<task type="auto">
  <name>Add property management dashboard and property inspection summary views</name>
  <files>
    backend/quotations/property_dashboard_views.py
    backend/quotations/urls.py
  </files>
  <action>
    Create `backend/quotations/property_dashboard_views.py` with two authenticated endpoints and wire them in `backend/quotations/urls.py`:
    1. `GET /api/quotations/property-management/dashboard/` (`PropertyManagementDashboardView`):
       - Allow `CONTRACTOR` (scoped strictly to properties/visits owned by or connected to `request.user`, following existing `SiteVisit.contractor=request.user` and `Property` access rules) and `ADMIN` (platform-wide read-only summary). Reject `CUSTOMER`, `PAINTER`, `SUPPORT`, and anonymous requests with `401`/`403`.
       - Support query filters: `q` (search property name/address/customer/area/description), `severity` (`ROUTINE`/`URGENT`/`SAFETY`), `paid_by` (`OWNER`/`TENANT`/`SHARED`), `trade` (category/custom trade name), `date_from`, `date_to` (ISO dates validated cleanly; invalid date -> `400`).
       - Return JSON containing:
         - `summary`: `total_properties`, `inspected_properties`, `scheduled_visits`, `overdue_visits`, `open_findings`, `urgent_findings`, `safety_findings`, `evidence_photos`, `quotes_from_inspections`, `estimated_total`, `owner_total`, `tenant_total`, `shared_total`.
         - `trade_breakdown`: array of `{ trade, count, estimated_total }` sorted by count desc.
         - `responsibility_breakdown`: array for `OWNER`, `TENANT`, `SHARED` with `{ paid_by, count, estimated_total }`.
         - `recent_findings`: up to 100 filtered inspection items with `id`, `site_visit_id`, `visit_reference`, `scheduled_date`, `visit_status`, `property_id`, `property_name`, `customer_name`, `area_tag`, `trade`, `description`, `severity`, `quantity`, `unit_name`, `estimated_rate`, `estimated_amount`, `paid_by`, `is_optional`, `photo_count`, `linked_quotation_id`, `linked_quotation_number` (matched via `QuotationItem.specification_details__source_inspection_item_id`, never cross-contractor!).
         - `recent_inspections`: recent site visits that have inspection items (with item count, photo count, severity counts).
       - Support `?export=csv`: return downloadable `text/csv; charset=utf-8` with `Content-Disposition: attachment; filename="property-inspections-YYYY-MM-DD.csv"` and neutralize CSV formula injection (`=`, `+`, `-`, `@`, `\t`, `\r` prefixed with `'`).
    2. `GET /api/quotations/properties/<int:property_id>/inspection-summary/` (`PropertyInspectionSummaryView`):
       - Enforce existing contractor/admin authorization (return `404` or `403` for unauthorized contractors so property existence is not leaked).
       - Return property header metadata, total measurements count, visit timeline (oldest/newest ordered desc), aggregated severity & `paid_by` totals, photo evidence list (`serialize_item_image`), and linked quotations generated from inspections.
    3. Use `select_related` and `prefetch_related` (no N+1 queries per inspection item) and `Decimal` arithmetic (`0.00` rounded to 2 places) — zero float math for money.

    AVOID: Creating new database tables or leaking another contractor's `Property`, `SiteVisit`, or `Quotation` data.
    USE: Existing `serialize_item_image` from `inspection_views.py` and `Decimal` aggregation.
  </action>
  <verify>backend\venv\Scripts\python.exe backend\manage.py check</verify>
  <done>Both endpoints mount cleanly under `/api/quotations/`, pass `manage.py check`, compute money strictly with `Decimal`, and neutralize CSV formula cells.</done>
</task>

<task type="auto">
  <name>Add multi-tenant aggregation and CSV escaping tests</name>
  <files>
    backend/quotations/test_property_dashboard.py
  </files>
  <action>
    Create `backend/quotations/test_property_dashboard.py` with real DB test records (two contractors A and B, one customer, one admin):
    - Create properties, visits, inspection items across `ROUTINE`/`URGENT`/`SAFETY`, `OWNER`/`TENANT`/`SHARED`, multiple trades, attached `SiteInspectionImage` rows, and one converted quotation carrying `source_inspection_item_id`.
    - Assert Contractor A's dashboard counts, `owner_total`, `tenant_total`, `shared_total`, `trade_breakdown`, `evidence_photos`, `quotes_from_inspections`, and `linked_quotation_number` match exact `Decimal` math.
    - Assert Contractor B sees **0** of Contractor A's properties/findings and gets `403`/`404` on Contractor A's `/properties/<id>/inspection-summary/`.
    - Assert `?severity=SAFETY` and `?paid_by=TENANT` filters narrow `recent_findings` properly, and invalid `?date_from=not-a-date` returns `400`.
    - Assert `?export=csv` sets `attachment` header, includes expected rows, and neutralizes a description starting with `=HYPERLINK("http://evil")` so the exported cell starts with `'=`.
    - Assert `CUSTOMER` and anonymous requests receive `403` / `401`.
    - Assert `ADMIN` sees cross-contractor aggregate counts.
  </action>
  <verify>backend\venv\Scripts\python.exe backend\manage.py test quotations.test_property_dashboard --verbosity=2</verify>
  <done>All tests in `quotations.test_property_dashboard` pass, proving exact math, tenant isolation, filter validation, role guards, and CSV injection protection.</done>
</task>

## Must-Haves
After all tasks complete, verify:
- [ ] Zero schema/migration changes required.
- [ ] Exact `Decimal` aggregation across severities, trades, and Owner/Tenant/Shared splits.
- [ ] Strict contractor isolation on both dashboard and per-property inspection summary endpoints.
- [ ] Safe CSV export with formula-injection escaping.

## Success Criteria
- [ ] `quotations.test_property_dashboard` passes with 0 failures.
- [ ] `manage.py check` reports 0 issues.
