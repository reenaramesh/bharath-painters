# Quotation Phase 3 verification and Phase 4 readiness

Date: 10 October 2026. Scope: historical contractor identity correction, browser verification, and a read-only Phase 4 audit. No Phase 4 features implemented.

## Result

The original historical contractor-name failure was reproduced before the correction. Issued quotations now read captured contractor identity in the owner API, customer portal detail/list and quotation PDF. Drafts retain current-profile display behavior. Revision cloning already copies the original snapshot; sending a revision now displays that preserved identity rather than the changed profile.

**Phase 3 is not fully verified for release.** Browser testing found two workflow blockers: special-wall creation is unreachable in the grouped workspace, and Continue to final quotation immediately saves the edited Draft. The latter was reproduced by observing a real Draft PATCH before any Save click. The browser audit intentionally exits with a failure for this defect.

## Changes and evidence

| Feature | Previous issue | Correction / finding | Files changed | Test result |
|---|---|---|---|---|
| Issued contractor identity | Owner API preferred current company/profile | Shared snapshot-first identity resolver for all non-Draft statuses; absent legacy keys fall back, saved empty values remain empty | `backend/quotations/identity.py`, `serializers.py` | Focused historical/status regressions executed |
| Customer portal | Detail/list company, owner, mobile, ID and logo followed live profile | Reuse the same resolver without changing response field names or access checks | `backend/quotations/views.py` | Portal detail/list and PDF snapshot regression executed |
| Quotation PDF | Renderer always preferred live profile and live logo | Draft-only preference for current profile; issued text/logo path/shape use saved values | `backend/quotations/professional_pdf.py` | PDF text and logo-path regressions executed; generated Draft PDF rendered and inspected |
| Future website snapshot | Website was absent from newly captured identity | Include existing contractor website in new snapshot JSON; existing snapshots are untouched | `backend/quotations/models.py` | Profile-change PDF regression executed; no model migration required |
| Regression coverage | Historical display regression failed | Tests for original/revised identity, all issued statuses, intentional blank values, missing legacy keys, logo layout/path and preserved totals/customer snapshot | `backend/quotations/test_identity_snapshot.py` | See final backend results below |
| Browser evidence | Previous responsive workflow was unverified | Opt-in Python Playwright audit using an isolated Django test database and API request routing | `backend/qa/quotation_browser_verification.py` | 25 screenshots at five widths; audit fails on premature save |

The Git checkpoint before this task is `refs/checkpoints/quotation-snapshot-2026-10-10`, commit `85a66d5c6f0f28340b4a71e4416d7c2d8e919891`. Existing workspace edits were preserved. No branch merge, deployment or production-data operation occurred.

## Browser execution

Real Chromium automation loaded the running local Vite frontend at port 5173. Every `/api/` browser request was routed to a temporary Django LiveServer test database; no existing local/backend quotation records were used or changed. Synthetic contractor, connected customer, property, version 3 measurement, rooms, products, brand and service were created exclusively in that test database.

| Scenario | Result |
|---|---|
| Saved measurement/version selection | Verified: version 3, Bedroom 1 and Living Room; 670 sqft walls and 100 sqft ceiling |
| Multiple rooms and surface groups | Verified: walls across two rooms plus a separate ceiling group |
| Materials and individual rates | Verified: Tractor Emulsion at 10; QA Texture at 20; brand and service controls exercised |
| Individual special wall | **Blocked:** existing special editor has no reachable creation control in the grouped workflow. Backend grouping/duplicate-surface tests cover the engine, not this missing UI action |
| Percentage and fixed line discounts | Verified: 10% on 6,700 and fixed 50 on 2,000; total 9,416.40 with 18% extra GST |
| Save Draft and reopen | Verified: initial Save Draft and restored groups/products/rates/line discounts |
| Edit and save | **Failed intended interaction:** Continue saves immediately. Edited line discount 15% persisted and total became 9,021.10 through that premature save |
| Overall percentage discount | Values verified: 10%, total 9,239.40; saved by the same defective Continue action at 390px |
| Overall fixed discount | Values verified: 125, total 10,118.50; saved by the same defective Continue action at 430px; reopening restored FIXED/125 |
| Saved preview / generated PDF | Verified gross 8,700.00, discount 125.00, GST 1,543.50 and total 10,118.50; PDF matches rooms, products, quantities and rates |
| Friendly group names in PDF | **Gap:** saved labels QA Normal Walls / QA Ceiling are absent; room/surface scope and products are printed instead |
| Final Edit details / explicit Save button | **Unverified:** premature Continue save prevents the intended final-details step; notes, terms and other final-step controls were not successfully exercised there |
| Failed-save rollback | Backend regression coverage executed. Browser failure-message and unsaved-navigation interactions were not exercised |
| Customer acceptance/rejection browser flow | Not executed; existing backend scenarios were rerun and source audited |

Widths tested: **360, 390, 430, 768 and 1440px**, each with a 1000px viewport height. Screenshots cover saved measurements, material dialog, create pricing, Draft detail and reopened assignments. All 25 captures measured document scroll width equal to viewport width. Material-dialog footers were inside the viewport at all five widths; animations were allowed to finish before capture. Scrollable content requires scrolling, as expected. This does not certify every menu, device height, customer portal screen or native PDF viewer.

Artifacts are in [quotation-phase3-verification](previews/quotation-phase3-verification/browser-results.json). Representative captures: [360px pricing](previews/quotation-phase3-verification/create-pricing-360.png), [390px Draft](previews/quotation-phase3-verification/draft-detail-390.png), [430px edit](previews/quotation-phase3-verification/edit-assignments-430.png), [768px material dialog](previews/quotation-phase3-verification/group-material-dialog-768.png), [1440px pricing](previews/quotation-phase3-verification/create-pricing-1440.png), [PDF render](previews/quotation-phase3-verification/verified-pdf-page-1.png), [generated PDF](previews/quotation-phase3-verification/verified-draft.pdf).

Console evidence includes a React option-value warning from the coats dropdowns. A headless blob-navigation `ERR_ABORTED` occurred when opening the PDF; the authenticated PDF response was successfully captured, parsed and rendered. Native PDF viewer interaction remains unverified. Exploratory captures mislabeled `edit-pricing-*` were removed; the final 25-capture manifest contains actual verified screen states.

## Phase 4: existing functionality and actual gaps

| Area | Existing capability | Gap / boundary | Source inspected |
|---|---|---|---|
| Preview | Builder HTML preview, saved owner/customer detail, temporary PDF preview rolled back in a transaction | Full edited-Draft final step blocked by Continue defect; friendly group labels differ between group editor and PDF | `QuotationBuilder.jsx`, `QuotationDetail.jsx`, `CustomerQuotation.jsx`, `QuotationPreviewPdfView` |
| PDF | Professional renderer; selectable section inclusion; products, scope, rates, discounts, GST, paise and amount in words; authenticated owner/customer downloads | Stable saved commercial identity now corrected. Theme/fonts remain current presentation preferences; logo is a stored file reference, not immutable embedded bytes | `professional_pdf.py`, `pdf_utils.py`, `QuotationPdfView`, `CustomerQuotationPdfView` |
| Customer portal | Permission-filtered quotation list/detail/PDF; Drafts hidden; summary and line-discount displays; actionable sent/latest versions | Contractor portal owner detail still fetches live customer/property labels for its display; that pre-existing mismatch was not modified. Customer/browser layout and response UI were not tested in this browser run | `CustomerQuotations.jsx`, `CustomerQuotation.jsx`, `QuotationDetail.jsx`, customer quotation views |
| Sharing links | `/customer-quotations/{id}` link, clipboard and native share support; customer signs in and backend checks access | No separate signed/expiring public quotation link was found. Public-link behavior is a future product decision, not an existing capability | `ShareDialog` in `QuotationDetail.jsx`, quotation URL routes |
| WhatsApp/email | `wa.me` prefilled message and `mailto` prefilled subject/body; share dialog after submit | Client-assisted sharing only; no quotation delivery queue, attachment delivery, delivery receipts or server-send endpoint found. External messages were not sent during testing | `QuotationDetail.jsx`, `QuotationSubmitView` |
| Send/status actions | Draft-only submit, connection guard, customer-account activation when needed and in-app notification; read-only issued records | Contractor Cancel transition is absent from this quotation UI/API. Support has a separate guarded Draft cancellation action. VIEWED/EXPIRED enum values exist, but no automatic quotation-view or expiry transition was found in this flow | `QuotationSubmitView`, `CustomerQuotationActionView`, `support_views.py`, status model/signals |
| Acceptance/rejection | Separate APPROVE/REJECT/REVISION actions, role/property permission checks, stage restrictions, latest-issued-version guard, response note/time | No validity-date expiry check in customer response handler; no separate signature/acceptance document or response timeline identified. These would need an agreed policy before implementation | `CustomerQuotationActionView`, `CustomerQuotation.jsx` |
| Revisions | Clone preserves snapshot, rooms/items and original version; editable Draft successor; resending required; previous-version link and added/removed/price summaries | Summary compares gross rate/amount and line matching; line-discount/specification-only changes have no dedicated explanation. No complete version timeline selector identified in quotation detail | `revision_utils.py`, `RevisionSummary.jsx`, serializer/detail/customer views |

These gaps are findings, not newly implemented requirements. Existing work scheduling, invoice conversion and accepted-revision handoff were inspected only as transition context and left unchanged.

## Recommended implementation sequence

1. Close the Phase 3 UI gate first: give Continue and Save separate stable controls so React cannot change the clicked button into a form-associated submit button during its click; add an interaction test proving Continue makes no PATCH. Expose the existing special-wall editor through the grouped workspace and exercise special selection, duplicate prevention and restored quantity deductions in Playwright.
2. Recheck final Draft fields, explicit Save feedback, unsaved warnings, invalid-save messages, rates and all four discount cases at all five widths. Reuse existing grouping and pricing code; avoid a new schema or calculator.
3. Agree document consistency rules: friendly group labels, snapshot customer/property display, legacy fields missing from old snapshots, original logo-asset retention and whether Draft/current presentation differences are intended. Add focused preview/portal/PDF comparison fixtures.
4. Complete quotation-only status policy: dedicated validated Cancel, viewed tracking and validity/expiry handling if approved. Preserve status enum values, backend authorization, explicit revisions and the separate CRM pipeline.
5. Define sharing scope before implementation: keep authenticated portal links or separately design revocable public links. Treat server email/WhatsApp delivery, attachments and delivery tracking as separate capabilities from current client-assisted sharing.
6. Expand revision summaries to explain scope/specification/discount changes and provide a clear version list. Test customer approval/rejection/revision and historical PDFs using isolated accounts, without extending into Work Orders.

## Compatibility and safety

No database migration is needed for this correction. `website` is an optional addition to newly captured JSON snapshots. API field names, routes, status values, authorization and pricing rules are unchanged. Existing saved snapshots, customer/property relationships, item scope and totals are not rewritten. Draft display continues using the current profile; issued display uses the existing captured snapshot, including for sent revisions.

Historical fields never captured cannot be reconstructed accurately from current profile data. Missing legacy keys therefore retain a compatible fallback. Old logo files must still exist for their saved references to render. Snapshot creation remains at first model save; this task does not change when a first Draft's identity is captured. PDF presentation settings remain live. These are explicit limitations, not claims of complete historical document-byte immutability.

The opt-in browser script creates an in-memory test schema with migrations disabled for speed. Backend regression runs use normal migrations against an isolated in-memory test database. Python Playwright and its Chromium binary were installed in the existing QA environment/user browser cache. No application runtime dependency was added.

Named quotation architecture/engine skills were not found locally. Available debugging, web testing and completion-verification guidance was used; the PDF skill's read-only rendering guidance was used to inspect the app-generated PDF. No document-authoring plugin, public sharing service or deployment was invoked.

## Executed checks

- Original failing historical-name test: reproduced `Changed Contractor` versus `Quotation Contractor Co` before correction.
- Focused frontend regression command: **31 passed, 0 failed**. Covers Draft permissions/save errors/navigation, grouped restoration/measurements, pricing/discounts and component integration. React test-renderer deprecation notices remain.
- Browser audit: **1 failed workflow audit** due to verified premature Continue saving; partial successful scenarios and 25 screenshots are listed above. No claim that the complete workflow passed.
- `makemigrations quotations --check --dry-run`: no changes detected. Local development email-backend warning is unrelated to quotation identity.
- Git whitespace diff check against checkpoint: passed; Git emitted existing line-ending notices.
- Backend final regression run: **64 passed, 0 failed**, normal migrations enabled, isolated SQLite test database; 82.048 seconds. Includes four new identity tests, the original historical regression, Phase 3 grouping/discount/calculation tests, Draft-only restrictions, stale-save handling and failed-save rollback. Earlier implementation/fixture failures were corrected before this final run; no remaining backend failure in this selected suite.

Reproduction commands (PowerShell, from project root):

```powershell
$env:DATABASE_URL='sqlite:///:memory:'
.\backend\.qa-venv\Scripts\python.exe backend/manage.py test quotations.test_identity_snapshot quotations.test_phase3 quotations.test_draft_repair quotations.tests.QuotationApiTests quotations.test_grouped_specifications quotations.test_drafts_submission --noinput --verbosity 1
.\backend\.qa-venv\Scripts\python.exe backend/qa/quotation_browser_verification.py
```

The browser command currently exits nonzero by design when it reproduces the Continue defect; read `browser-results.json` for partial coverage. It requires the local frontend on port 5173 and installed Python Playwright/Chromium.
