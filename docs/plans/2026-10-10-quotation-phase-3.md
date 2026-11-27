# Quotation Phase 3 implementation plan

Goal: extend the installed grouping and quotation engine with multi-surface work groups and exclusive line/overall discounts; preserve Draft reliability and historical quotations.

Phase 1/2 prerequisite checks: 15 backend repair tests and 11 focused frontend tests passed on the current repository. Existing historical contractor snapshot failure is unrelated; browser verification remains unavailable until a browser connects.

Design: add optional/defaulted discount fields to existing quotation/item models, keep item `amount` and quotation `subtotal` as gross values, and calculate effective reductions in the existing backend totals engine. Overall and per-line modes are exclusive. Persist inactive discount settings for restoration, but apply only the selected mode. Reuse existing measurement references/specification JSON for multi-surface groups, masters and special-wall allocation.

- [x] Add failing grouping, discount and persistence regressions.
- [x] Extend grouping calculations/validation and restoration for selected surface types.
- [x] Add non-destructive migration and extend existing serializer totals with Decimal discount arithmetic.
- [x] Add line discount controls to grouped and legacy editor/builder paths; preserve master IDs and specifications.
- [x] Share frontend pricing arithmetic across previews; show effective line discounts in saved detail/customer/PDF views.
- [x] Exercise create/group/price/discount/save/reopen/edit/save/preview, rollback, duplicates and all GST modes.
- [x] Run migration-enabled backend regressions, frontend tests, lint and build; attempt browser desktop/360/390/430 checks.
- [x] Deliver completed/failed/unverified matrix, affected files and migration/API implications.

No deployment, historical data backfill or unrelated module changes. The migration was tested on isolated databases and applied only after verifying the configured database was workspace-local SQLite, creating a complete backup, and checking that its plan contained only three added fields. All pre-existing quotation and line column values and row counts matched after the migration. Browser viewport verification was attempted but no browser was connected.
