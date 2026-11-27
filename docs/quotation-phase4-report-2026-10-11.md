# Quotation Phase 4 — document consistency, authenticated sharing and revisions

Date: 11 October 2026. Baseline: Phase 3 readiness and unified Create/Edit reports. This batch completes corrections around existing quotation documents, authenticated sharing and customer-response workflows. New public-link, delivery and status policies are deferred explicitly below.

## Corrections

| Feature | Previous issue | Correction | Application files | Verification |
| --- | --- | --- | --- | --- |
| Customer/site snapshot | Detail displayed live names/city; PDF fell back to current address/GST when saved values were empty | Shared saved customer/property presentation; missing legacy keys retain a fallback, captured empty values stay empty | `document_identity.py`, `serializers.py`, `professional_pdf.py`, `QuotationDetail.jsx`, `views.py` | Backend snapshot/PDF regression |
| Grouped scope captions | Portal included generated group strings and area suffixes; PDF/detail used surface and room captions | Portal and revision summaries reuse the existing PDF scope-label utility; stored scope unchanged | `views.py`, `revision_utils.py` | Backend and browser/PDF comparison |
| Portal category/terms | Valid category-only lines displayed blank; notes occupied the legacy terms field and separate payment/quotation terms were omitted | Add saved category and separate notes, conditions, payment/work details and GST metadata; keep the legacy terms key compatible | `views.py`, `CustomerQuotation.jsx` | Portal regression and browser fixtures |
| Revision comparison | Discount-only and specification-only edits could report no changes | Explain line discounts, saved scope/specifications, overall discounts, GST and notes; compare net prices using existing discount calculations | `revision_utils.py`, `QuotationRevisionDetails.jsx`, both detail pages | Focused backend/frontend cases |
| Revision identity | A description/material edit could lose grouped line matching | Match existing saved assignment IDs; keep deterministic legacy matching and added/removed summaries | `revision_utils.py` | Specification-only regression |
| Version history | No complete version selector | Read-only version cards link to existing role-specific detail routes; owner sees Drafts, customer sees issued versions only | `serializers.py`, `revision_utils.py`, `views.py`, shared component and both detail pages | Draft privacy/history and role tests, browser captures |
| Mobile net comparisons | Generic mobile table conversion hid current net/difference behind another interaction | Compact cards show Previous net, Current net and Difference together; desktop retains the table | Shared component and both detail pages | Rendered component checks and 360/390/430px captures |
| Sending/customer actions | Detail Send lacked confirmation; pending actions could be clicked again | Confirm saved-Draft sending; lock pending send/customer response actions without changing backend transition policies | Both detail pages | Browser cancellation/failure/retry, existing backend transitions |
| Authenticated sharing | Copy/native-share failure had no useful feedback; custom overlay lacked native dialog focus behaviour | Scrollable native dialog, focus restoration, explicit clipboard success/failure and native-share cancellation handling; existing links retained | `QuotationDetail.jsx` | Browser link/clipboard/dialog checks |

Scope/specification display uses readable business labels and hides internal trace identifiers. Changed product/service/unit references are identified as changed selections; saved names and scope remain available in the quotation.

## Exact changed files

Application:

1. `backend/quotations/document_identity.py` — new shared customer/property snapshot presentation.
2. `backend/quotations/professional_pdf.py` — customer/site values use that presentation.
3. `backend/quotations/revision_utils.py` — permission-scoped history, stable group matching and fuller revision comparison.
4. `backend/quotations/serializers.py` — additive read-only property details/history and shared customer details.
5. `backend/quotations/views.py` — customer portal/list snapshots, category and saved terms/GST metadata, existing scope labels and issued-only history.
6. `frontend/src/components/QuotationRevisionDetails.jsx` — new shared history, specification/discount details and mobile net comparisons.
7. `frontend/src/pages/QuotationDetail.jsx` — saved party labels, history/comparison, confirmed Send and accessible sharing feedback.
8. `frontend/src/pages/CustomerQuotation.jsx` — history/comparison, saved category/service/terms display and pending response guards.
9. `frontend/src/components/GroupedQuotationWorkspace.jsx` — explicit accessible names for existing Primer/Paint Coats dropdowns; selections and behaviour unchanged.

Tests/documentation:

10. `backend/quotations/test_phase4.py` — ten focused document, history, discount/GST, response and privacy regressions.
11. `backend/qa/quotation_phase4_verification.py` — isolated native Python Playwright workflow.
12. `frontend/src/utils/quotationDocuments.integration.test.mjs` — three rendered shared-component checks.
13. `frontend/src/utils/quotationDraftPermissions.integration.test.mjs` — existing page harness imports updated for shared revision components.
14. `docs/plans/2026-10-11-quotation-phase4.md` — execution scope and safety baseline.
15. This report, plus generated evidence under `docs/previews/quotation-phase4/`.

## Compatibility and safety

No model, migration, financial calculation, existing route, request field or status enum changed. Detail responses add read-only `property_details` and `revision_history`; customer details add saved email/GST values. Existing revision summary keys and gross-price meanings remain intact; net values and new comparison sections are additive. Existing clients can keep using previous fields.

Customer portal responses also add `service_category`, separate `notes`/`terms_conditions`/`payment_terms`/work details and GST mode/percentage. The old `terms` field continues returning notes for compatibility. Category and service names are shown together without hiding an existing service name.

Version history filters contractor, customer, property and non-deleted records. It is generated only after existing detail authorization. Serializer history includes Drafts only for the issuing contractor; the customer portal excludes Drafts. A customer's unrelated detail/PDF requests remain 404. Atomic Draft, submission and customer response APIs retain existing permissions and validators.

No saved commercial quotation, measurement, customer or property record was rewritten by this task. Tests use synthetic isolated test databases. Existing revision cloning/status changes are exercised only in those fixtures. Regenerated PDFs now honor captured empty party fields rather than leaking newer profile values; stored snapshots and totals are untouched. Historical PDF headings and layout rules remain unchanged. Legacy missing snapshot keys and unavailable logo assets cannot be reconstructed reliably; exact historical document-byte immutability is not claimed.

Work branch: `feature/quotation-phase4-2026-10-11`. Before-edit checkpoint: `refs/checkpoints/quotation-phase4-2026-10-11`, commit `216cd594f05479895f6f65e5568904c415f779d6`. The normal Git index was not changed. No deployment, external message, destructive migration or production-data mutation occurred. Pre-existing Work Order/mobile/QA changes were preserved.

## Executed checks

| Check | Result |
| --- | --- |
| Backend Phase 4, identity, builder compatibility, atomic Draft repair, Phase 3/blockers/grouping and two existing revision/schedule regressions | **55 passed**, 87.024 seconds; normal test migrations, isolated SQLite database |
| Frontend shared builder, pricing, atomic payloads, grouping/restoration, permissions, submission and document components | **37 passed**; existing React test-renderer deprecation notices |
| Native Chromium Phase 4 workflow | **1 passed**, 56.357 seconds; includes coats/specification edit, saved category/terms, all five widths, PDF and responses |
| Scoped Oxlint | Passed |
| Vite production build | Passed; 2,138 modules, 33.93 seconds |
| Quotation migration dry run | No changes detected; unrelated development email-backend warning |
| Python compilation and scoped Git whitespace checks | Passed |

Initial new backend tests reproduced missing history/comparison data and scope-caption mismatch. A later test fixture omitted mandatory Draft rooms; it was corrected to submit the existing full room/item payload without weakening production validation. Early browser failures were harness selector/URL-encoding/refresh-wait issues; corrected runs completed. The intentional customer-action 503 verifies failure handling, not an unresolved production failure.

Final browser evidence has no routing errors, no uncaught page errors and exactly one HTTP error: the deliberately injected customer-action 503. Earlier navigation-related route warnings were investigated with method/path/error classification; they do not remain in the final run. Primer/Paint Coats accessible labels were made explicit after the browser selector check exposed unstable implicit names. No final failure remains in the executed selected suites.

Backend cases include captured blank address/GST, owner/portal/PDF identity, discount-only net comparisons, specification-only comparisons, issued-only customer history, unauthorized detail/PDF access, overall discount/GST/notes comparison, repeated revision response and rejection preserving scope/totals. Existing suites cover atomic rollback/stale edits, Draft-only permissions and revision scheduling preservation.

Reproduction from `backend/` (PowerShell):

```powershell
$env:DATABASE_URL='sqlite:///:memory:'
.\.qa-venv\Scripts\python.exe manage.py test quotations.test_phase4 quotations.test_identity_snapshot quotations.test_builder_compatibility quotations.test_draft_repair quotations.test_phase3 quotations.test_phase3_blockers quotations.test_grouped_specifications quotations.tests.QuotationApiTests.test_customer_requested_revision_must_be_resent_after_edit quotations.tests.QuotationApiTests.test_in_progress_revision_preserves_schedule_and_receipts --noinput
$env:PYTHONPATH='.'
.\.qa-venv\Scripts\python.exe qa/quotation_phase4_verification.py
```

The browser script requires the existing frontend at localhost:5173, Python Playwright and Chromium in the QA environment. It routes browser API calls to a temporary Django LiveServer database rather than the saved local backend.

Browser sequence: confirmed Send → authenticated Share → customer Review → Request Changes → contractor Edit Draft → percentage/fixed discounts and specification edit → explicit Save → Send revision → customer history/comparison → PDF → cancelled Accept → injected failed Accept → retry Accept → separate quotation Reject. Original total remains ₹4,700.00; revised total is ₹4,330.00. Real WhatsApp/email messages are not sent.

## Screenshots and PDF

Captures are produced at **360, 390, 430, 768 and 1440px**, with no document horizontal overflow in captured states. The complete run produces 40 full-page captures covering sharing, issued customer quotation, revision request, owner Draft history, customer revision history, response failure, acceptance and rejection.

- [Sharing, 360px](previews/quotation-phase4/authenticated-share-360.png)
- [Customer revision, 390px](previews/quotation-phase4/customer-revision-history-390.png)
- [Owner Draft history, 1440px](previews/quotation-phase4/owner-draft-history-1440.png)
- [Customer revision, 1440px](previews/quotation-phase4/customer-revision-history-1440.png)
- [Generated customer PDF](previews/quotation-phase4/customer-revision.pdf)
- [Rendered PDF first page](previews/quotation-phase4/customer-revision-pdf-page-1.png)
- [Machine-readable browser results](previews/quotation-phase4/browser-results.json)

Mobile/tablet/desktop captures and PDF rendering were inspected. The revised coats, readable scope, current/previous net amounts, category, separate saved terms and final ₹4,330.00 total display consistently. Native sharing on an actual phone and screen-reader/axe audits were not executed.

## Refresh behaviour checked separately

Create has no automatic server save or browser recovery cache. Confirming a refresh loses unsaved form/group/material/rate/discount state and returns to Stage 1. URL-provided source selections may reload. The native browser test changes validity, advances to Stage 2, accepts the `beforeunload` warning, then verifies Stage 1/default validity and unchanged quotation count. Existing Edit verification restores only the last saved Draft after refresh. **Autosave/recovery was not introduced**: saving remains explicit, as approved.

## Remaining capabilities and later decisions

- Friendly group titles remain workspace labels; issued documents retain established surface/room captions. This batch aligns portal/PDF/detail scope rather than changing historical templates.
- Authenticated customer portal links, client-assisted WhatsApp/email and clipboard sharing are supported. Revocable public links, server delivery, attachments/receipts and delivery tracking remain separate enhancements.
- Contractor cancellation, automatic viewed/expiry transitions, validity-based response restrictions and signatures require explicit business-policy decisions; existing status rules remain unchanged.
- Unsaved Create recovery/autosave would be a separate improvement. A refresh warning is not persistence.
- No full unrelated application suite, production-data scan, real customer acceptance or live external delivery was run.

The four-phase repair roadmap reaches its document/sharing/revision batch here. Deferred enhancements are not silently implemented as extra phases.
