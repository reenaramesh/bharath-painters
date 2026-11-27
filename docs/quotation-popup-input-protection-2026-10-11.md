# Quotation popup input protection — 11 October 2026

The Paint Areas backdrop called the same close handler as Cancel. That handler removed the dialog and cleared its recovery state, so an accidental outside click could erase an unfinished form.

Outside clicks now keep quotation input dialogs open. Cancel, the close icon and Escape check whether selections, specifications or rate differ from the initial form. Changed forms require confirmation before discarding; declining confirmation keeps all values. Unchanged forms can close normally. Save Paint Areas still explicitly transfers the assignment into the builder; Save Draft remains the server save.

This protection covers Create/Edit Paint Areas, grouped Special Wall and General Service dialogs. Read-only measurement/details dialogs keep their existing dismissal behavior. Existing browser recovery continues to restore unfinished input dialogs after refresh or reopening.

## Files changed

- `frontend/src/components/GroupedQuotationWorkspace.jsx`: optional backdrop dismissal; immutable initial form/rate comparison; guarded explicit dismissal for input dialogs.
- `frontend/src/utils/groupedQuotation.integration.test.mjs`: reproduce outside-click data loss, verify retained inputs and declined close/cancel prompts, protect General Service, verify confirmed discard creates no service.
- `backend/qa/quotation_recovery_verification.py`: real outside click, close icon, Escape and Cancel tests on the populated Paint Areas dialog; accept the deliberate Edit deselection discard.
- This report and updated verification artifacts in `docs/previews/quotation-recovery/`.

## Executed verification

- The outside-click regression failed before implementation with zero dialogs remaining; it passes with the form and values intact after the fix.
- **46 focused frontend tests passed**, including grouping, Draft restoration, discounts/GST, permissions and save/submission tests.
- **1 native Chromium workflow passed**, 82.763s, using isolated synthetic Django records. Outside clicks preserved the dialog; declining Close, Escape and Cancel preserved name, description, product and rate. Refresh/reopening, source failures, atomic save rejection/retry and explicit discard still passed.
- Scoped Oxlint, production build, Python compilation and whitespace checks passed.
- Forty screenshots cover 360, 390, 430, 768 and 1440px with document overflow checks. The populated form capture occurs after the dismissal-protection assertions.

No production backend changes, migrations, historical-record edits, server autosaves, staging, push or deployment. The backend unit suite was not rerun for this popup-only change; the browser test exercised existing Draft APIs. Other unrelated application's popups and physical devices were not audited.

Inputs already cleared by the old close behavior cannot be reconstructed unless a saved Draft or another recovery copy still contains them. The correction prevents future accidental dismissal from deleting those inputs. Deliberately confirming discard still removes the unfinished popup changes.

- [Protected populated Paint Areas — 390px](previews/quotation-recovery/recovered-open-paint-area-390.png)
- [Browser results](previews/quotation-recovery/browser-results.json)

Checkpoint: `refs/checkpoints/quotation-popup-2026-10-11`, `778d7bd7e3007dedca366f3a4aebbaa013f3dde9`.
