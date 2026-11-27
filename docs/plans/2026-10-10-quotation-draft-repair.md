# Quotation Draft Repair — Phase 1 and Phase 2

**Goal:** Repair Draft permissions and reliable saving without changing historical quotations or rebuilding the quotation engine.

**Architecture:** Keep current models, calculations and workflow actions. Add an owner-scoped atomic Draft endpoint using the existing serializer, locked quotation row and required `expected_updated_at` token. The editor submits ordered room snapshots and indexed line references together; unchanged IDs remain stable.

**Execution:** Inline, using focused regression tests before implementation. Git checkpoint: `refs/checkpoints/quotation-repair-2026-10-10`.

- [x] Confirm audit findings and preserve existing unrelated changes.
- [x] Repair connected-customer test fixtures; reproduce rollback, stale-save and permission failures.
- [x] Add atomic Draft saving, pre-validation of room/item references and optimistic concurrency; keep existing routes compatible.
- [x] Restrict detail/editor UI to authorized Drafts; remove both status dropdowns, retain explicit workflow actions.
- [x] Switch both editors to one save, preserve saved fields/measurement version and display useful errors and unsaved-change warnings.
- [x] Run focused frontend/backend regressions and build; inspect desktop/360/390/430 if browser access is available.
- [x] Deliver feature/file/test matrix, compatibility details and remaining discrepancies.

Out of scope: validity policy, quota alignment, historical snapshot repair, revision filtering/comparison, Work Orders, discount schema changes, deployment and production data changes. No migrations are planned. Existing Send/Accept/Reject actions remain; cancellation is not currently a quotation action and will not be invented in these phases.

Final verification: frontend 21/21 passed; backend 51/52 passed with all 15 repair tests passing. The existing historical contractor snapshot failure remains. Build and targeted lint passed. Browser viewports were unavailable and are explicitly unverified; see the delivery report.
