# Quotation reliability repair — Phase 1 and Phase 2

Date: 10 October 2026. Baseline: [quotation workflow audit](quotation-workflow-audit-2026-10-10.md).

Scope: authorized Draft editing/deletion, explicit status actions, atomic Draft saving, restoration and focused regression tests. No Work Orders, new discount schemas, historical-record repair, migrations, deployment or production-data changes.

Git checkpoint created **before editing**: `refs/checkpoints/quotation-repair-2026-10-10`, commit `2daa301af4dcd4c6d6ab0a3eb60e31beed800090`. It preserves the existing workspace without moving the working branch or replacing pre-existing changes.

## Delivery matrix

| Feature | Previous Issue | Correction | Files Changed | Test Result |
|---|---|---|---|---|
| Edit/Delete permissions | Detail offered actions on preserved versions; direct edit routes loaded editable forms | Server reports `can_edit`/`can_delete`; UI checks flags and Draft status; submitted direct edit URLs are read-only; disconnected Drafts explain why editing is unavailable | `serializers.py`, `views.py`, `QuotationDetail.jsx`, `QuotationEdit.jsx`, regression tests | Passed ? frontend and backend permission regressions |
| Status handling | Both editors offered a status dropdown whose changes the server ignored | Removed both dropdowns; Draft is displayed clearly; Draft save rejects status input; existing Send, customer Accept/Reject and explicit revision actions remain | `draft_serializers.py`, both editors, detail regression test | Passed ? frontend and backend status regressions |
| Atomic save | Room sync committed before quotation PATCH; updates could leave partially saved values | One locked, transactional Draft operation validates references and grouped specifications before replacing data; metadata, rooms, lines and totals save together; late failures roll back | `draft_serializers.py`, `serializers.py`, `views.py`, `urls.py`, both editors, `quotationDraftSave.js` | Passed ? validation failure and late-failure rollback regressions |
| Concurrent edits | A stale editor could overwrite newer saved values | Required `expected_updated_at` token; stale Draft endpoint requests return 409; legacy updates, room sync, deletion and Send lock the same quotation row | `draft_serializers.py`, `views.py`, save utility and regression tests | Passed ? stale-save/permission regressions; PostgreSQL parallel execution unverified |
| Draft restoration | Saving could replace custom fields/units or confuse quotation-room IDs with property-room IDs | Preserve saved room snapshots, item IDs, custom fields/units and specification metadata; retrieve the pinned measurement; map room IDs by their correct namespace | `QuotationEdit.jsx`, `GroupedQuotationDraftEditor.jsx`, `groupedQuotationDraft.js`, `quotationDraftSave.js`, tests | Passed ? frontend restoration and repeated edit; real grouped backend roundtrip |
| Feedback and unsaved changes | Legacy save lacked Draft feedback; errors were inconsistent; navigation could discard edits | Existing saved-Draft notification used by both editors; nested validation/conflict messages; safe server-failure message; edits retained on failure; controls disabled during save; navigation/reload warnings | Both editors, `useDraftUnsavedChanges.js`, `draftNavigation.js`, save utility, tests | Component and navigation regressions pass; browser checks remain unverified |
| Current test fixtures | Missing connected-customer fixtures masked quotation validation; a test expected hard deletion | Add connected relationships, including the customer-mismatch fixture; assert existing soft deletion; production guards remain in place | `tests.py`, `test_draft_repair.py` | Passed ? current fixtures; full suite has the separate historical failure below |

## API and database compatibility

- No models, database status values or CRM lead statuses changed. No migration is required.
- Added `PATCH /api/quotations/{id}/draft/`. It accepts `expected_updated_at`, the complete ordered `rooms` list, complete `items` list and editable metadata. Unchanged metadata may be omitted. Lines reference saved room IDs or zero-based `room_index` values. Successful responses retain the existing quotation representation.
- Existing room IDs and line IDs remain stable when retained. New rooms/lines receive new IDs. Room and line IDs must belong to this Draft; duplicates, foreign references and invalid indexes are rejected. Group references must match the saved measurement/version.
- This save preserves customer, property, measurement, quotation type and lead relationships. It rejects attempts to reparent the Draft through this endpoint.
- Added read-only `can_edit` and `can_delete` response fields. The updated frontend requires this backend version; install the backend changes before the frontend in any later rollout.
- Existing detail PATCH and room-sync routes remain available for compatibility. Detail updates now roll back atomically and reject foreign nested room/line references. Room sync updates the quotation timestamp so an open editor detects its changes.
- **Legacy clients still using room-sync followed by PATCH retain their old multi-request behavior and have no required stale-edit token.** They must adopt the new endpoint for the same atomic/concurrency guarantees. Requiring tokens on existing routes would be a separate compatibility decision.
- Locking Draft save, legacy update, room sync, deletion and Send prevents those operations from interleaving on databases supporting row locks. Actual parallel PostgreSQL sessions were not exercised.

## Rechecked audit findings

| Audit finding | Current result |
|---|---|
| 1. Edit/Delete offered for preserved quotations | Repaired in these phases |
| 2. Editable status field silently ignored | Removed from both editors; explicit existing actions preserved |
| 3. Two-request save and non-atomic update | Both editors migrated to the new atomic endpoint; legacy serializer updates also atomic |
| 4. Validity not enforced during customer approval | Confirmed in current action handler; deferred policy work |
| 5. Creation quota rules differ by route | Confirmed: guarded `/create/` and unguarded list creation remain; deferred |
| 6. Pending-connection Draft wording versus creation guards | Confirmed; message remains outside these phases; editing now reflects the existing connection guard |
| 7. No Needs revision filter | Confirmed in current list controls; deferred |
| 8. Historical contractor identity changes | Existing failing test reproduced; live profile still overrides saved identity; deferred |

## Files changed in this repair

Backend:

- `backend/quotations/draft_serializers.py` — new Draft contract and reference validation.
- `backend/quotations/serializers.py` — action flags, nested ownership checks, atomic updates, ordered room handling and controlled room replacement.
- `backend/quotations/views.py` — Draft endpoint, quotation locks and room-sync timestamp invalidation.
- `backend/quotations/urls.py` — additive Draft route.
- `backend/quotations/tests.py` — connected fixtures and correct soft-delete expectation.
- `backend/quotations/test_draft_repair.py` — 15 focused repair regressions.

Frontend application:

- `frontend/src/pages/QuotationDetail.jsx` — authorized Draft actions.
- `frontend/src/pages/QuotationEdit.jsx` — direct-route guard, pinned measurement loading, atomic save, restoration and feedback.
- `frontend/src/components/GroupedQuotationDraftEditor.jsx` — atomic grouped save, retained snapshots and save-state controls.
- `frontend/src/utils/groupedQuotationDraft.js` — retain saved custom fields, units and specification metadata.
- `frontend/src/utils/quotationDraftSave.js` — ordered room references, single-save payload and useful errors.
- `frontend/src/utils/draftNavigation.js` — guard app navigation, browser Back/Forward and reload.
- `frontend/src/hooks/useDraftUnsavedChanges.js` — bind the guard to each editor's dirty state.

Frontend regressions:

- `frontend/src/utils/groupedQuotationDraft.test.mjs`
- `frontend/src/utils/groupedQuotationDraft.integration.test.mjs`
- `frontend/src/utils/quotationDraftSave.test.mjs`
- `frontend/src/utils/draftNavigation.test.mjs`
- `frontend/src/utils/quotationDraftPermissions.integration.test.mjs`

Documentation:

- `docs/plans/2026-10-10-quotation-draft-repair.md`
- `docs/quotation-repair-phase-1-2-2026-10-10.md`

Pre-existing changes in quotation files and unrelated modules were preserved. No unrelated module was edited by this repair.

## Executed verification

| Check | Result |
|---|---|
| Relevant frontend utilities/component regressions | **21 passed, 0 failed** |
| Relevant backend suites, migrations enabled, isolated in-memory SQLite | **52 ran: 51 passed, 1 failed** |
| New repair regressions within that backend run | **All 15 passed** |
| Django system checks | **No issues** |
| Targeted frontend lint | **Passed, no diagnostics** |
| Final Vite production build | **Passed**, exit 0, 16.16 seconds |
| Tracked repair diff whitespace checks | **Passed** |
| Desktop / 360 / 390 / 430 browser layout checks | **Not executed** — no connected browser |

Frontend, from `frontend`:

```powershell
node --test --test-isolation=none src/utils/groupedQuotation.integration.test.mjs src/utils/groupedQuotationDraft.test.mjs src/utils/groupedQuotationDraft.integration.test.mjs src/utils/quotationMeasurementTables.test.mjs src/utils/quotationDraftSave.test.mjs src/utils/draftNavigation.test.mjs src/utils/quotationDraftPermissions.integration.test.mjs
npm.cmd run build
```

React emitted the existing `react-test-renderer` deprecation notice. These tests are not live-browser end-to-end tests.

Backend, from `backend`:

```powershell
$env:DATABASE_URL='sqlite:///:memory:'
.\.qa-venv\Scripts\python.exe manage.py test quotations.test_draft_repair quotations.tests.QuotationApiTests quotations.test_grouped_specifications quotations.test_drafts_submission --noinput --verbosity 1
```

The remaining failure is `QuotationApiTests.test_submitted_quotation_keeps_historical_master_and_profile_values`: expected saved company name `Quotation Contractor Co`, received live profile name `Changed Contractor`. It was reproduced in the baseline audit and again here. The full selected suite is **not green**; that failure was neither suppressed nor weakened. All new Draft repair regressions passed. Earlier fast regression runs used model-created test tables with migrations disabled; the final result above used the normal migration-enabled Django test runner.

## UI verification boundary

Automated component tests verify Draft labels, Edit/Delete visibility, direct-route denial, single saves, validation/conflict messages, retained fields and saved-Draft navigation feedback. Navigation tests exercise warning/confirmation, clean-save behavior, reload warnings and cancelled browser Back restoration.

**Desktop and 360px, 390px and 430px visual/browser checks were not executed.** Browser discovery returned no connected browser. No screenshots, touch interaction, computed layout, overflow or live browser history behavior are claimed as verified. The editors reuse existing components and styles; this is not a redesign.

## Remaining discrepancies and later phases

1. Historical contractor identity still follows the live profile; its existing regression remains a failure. Fixing historical document presentation is outside the approved first two phases.
2. Expiry enforcement, consistent creation quota guards, pending-connection messaging and revision filters remain as described in the audit.
3. No quotation Cancel action currently exists. The removed status dropdown was not a valid cancellation mechanism. A validated cancellation policy/action requires a later phase; existing Send, Accept/Reject and revision actions are retained.
4. Legacy API clients need migration to the new Draft operation for atomic saves and stale-write protection.
5. Browser viewport checks and actual simultaneous PostgreSQL transactions remain outstanding. Optional conflict comparison/merge and revision comparison are later UI work.
6. The audit's unrelated jobs messaging failure was not rerun in this repair, and no jobs/Work Orders module was changed.

Quotation-specific architecture/engine/safe-coding skills were not found in the installed skill files. The repair reuses the repository's existing architecture and calculations. Planning, test-driven development, security-review and verification guidance informed the work; the installed browser/QA tooling could not establish a browser connection.
