# Contractor Work Order simplification — 10 October 2026

Implemented the margin-only Contractor Work Order Draft flow over the existing quotation and outsourcing models. Open Platform publication is deliberately isolated as a later integration phase. No deployment or historical-record conversion was performed.

## Audit and checkpoint

- Checkpoint: `refs/checkpoints/work-order-simplification-2026-10-10`, commit `9dff6d0410eb279a314d38e68d30155957af53aa`. The active branch/index was preserved. The checkpoint captures tracked workspace changes; pre-existing untracked artifacts remain separate.
- Read-only inspection of local Work Order #7 found a Draft, With Material, quotation revision 1, three scope/source lines, legacy pricing and no margin snapshot. Its saved records were left unchanged.
- Existing implementation already had linked quotation revisions, independent subcontract quote lines, role/connection checks, atomic Draft pricing updates, stale timestamp protection, duplicate-create keys, status transition events, recipient acceptance/rejection, PDFs and subcontract operational workflows.
- The old builder offered editable rates, labour adjustments and line/overall discounts, selected partial scope, and repeated scope/pricing sections. Source prices had private storage, but a complete immutable margin-source snapshot and independent location permissions were missing.
- Existing Jobs is a wage-based marketplace with daily/weekly rates, painter requirements, applications and eligibility. It does not currently model an issued Work Order's scope/pricing agreement.
- Applied installed premium UI and equivalent security/QA procedures. Requested module-audit, safe-coding and Bharath quotation architecture/engine/QA skills were unavailable; this did not block implementation.

## Corrected workflow

1. Select an approved saved Customer Quotation and connected vendor. Import every line in saved identifier order; no line exclusion, quantity, original rate, material or scope editing in the margin builder.
2. Choose line-by-line or overall margin. Each margin uses a compact `%` / `₹` selector immediately before the numeric input. Only the selected mode deducts from payable.
3. Preview calculations through the backend without saving. The basis is the accepted quotation's post-customer-discount, pre-tax amount; included GST is removed from the basis and Work Order GST is applied separately through the existing calculation engine.
4. Save explicitly as Draft. Store the complete source snapshot, active and inactive margin choices, derived rates/amounts, independent permissions, vendor and existing terms. Create retries reuse the creation key; atomic edits require the last saved timestamp.
5. Reopen in the same margin editor, save explicitly, and preview/download the five-column vendor PDF. Failed saves retain form edits and old saved values; stale saves return HTTP 409.
6. Explicitly issue using the existing confirmed status transition, then share the authenticated recipient link. Viewing, previewing, downloading and copying a link do not issue or accept an agreement.
7. Recipient sees agreed scope, quantities, derived vendor rates and amounts, permitted site details, and existing Accept/Decline actions. Issued contractor/vendor names are frozen. Rejected/withdrawn offers can start a new offer for another connected vendor without rewriting the earlier offer/history.

Source commercial scope is frozen when the Draft is created. Category identifiers/names, custom service/product/brand descriptions, long descriptions, grouped scope, room/surface details, coats, primer, units, quantities, pricing and quotation notes/terms are retained. Later source changes do not re-import over the saved snapshot.

Legacy agreed orders retain their existing pricing and PDF path. A legacy Draft must explicitly confirm replacement before its pricing is converted to full-source margins. Nothing automatically converts Work Order #7 or another saved record.

## Pricing and privacy

- Percentage/fixed margins cannot exceed 100% or the eligible amount. Duplicate or missing source lines and unauthorized financial overrides are rejected.
- Overall allocations use Decimal arithmetic and deterministic largest-remainder allocation so persisted line amounts equal the subtotal exactly.
- Derived vendor rates can require more than two decimals. Exact rates are saved in existing JSON specifications and returned as decimal strings; the existing two-decimal model rate remains populated for compatibility. The backend-generated exact amount is authoritative for margin lines.
- Default recipient responses and PDFs exclude private pricing, original customer rates/totals and retained margins. They also exclude precise site pin, full address and customer contact unless individually enabled.
- Optional **Show Pricing Adjustment to Vendor** exposes only the intended comparison projection, never the private source object. It is frozen with the issued offer's settings.
- Precise pin uses the property's saved HTTPS Google Maps link. No coordinates are invented. Address and contact permissions are independent; contact defaults off.
- Owner-only Open Platform preview always exposes only approximate city, approved vendor scope/rates/amounts and payable, even when all recipient permissions/transparency are enabled.
- Existing source quotation IDs/revision references remain API-compatible. The source quotation itself is never modified by Work Order saving.

## Exact files changed for this task

| File | Change |
| --- | --- |
| `backend/outsourcing/margins.py` (new) | Margin validation, complete source snapshot, cent allocation and derived pricing |
| `backend/outsourcing/sharing.py` (new) | Independent recipient permissions, optional comparison and safe open projection |
| `backend/outsourcing/pricing.py` | Dispatch margin saves through existing atomic engine; restore frozen scope/specifications |
| `backend/outsourcing/models.py` | Persist backend-authoritative margin line amounts through existing JSON; no field change |
| `backend/outsourcing/serializers.py` | Exact vendor rates, private/public projections and issued names |
| `backend/outsourcing/workflow.py` | Freeze issuing/vendor identity on explicit issue |
| `backend/outsourcing/views.py` | Authorized calculation-only preview and owner-only open preview |
| `backend/outsourcing/urls.py` | Two additive preview routes |
| `backend/outsourcing/pdf.py` | Five-column margin PDF, permitted location/contact, readable labels and optional comparison |
| `frontend/src/components/CreateSubcontractOffer.jsx` | Full-source import, shared margin editor, explicit save, unsaved-change guard and secondary details |
| `frontend/src/components/WorkOrderPricingFields.jsx` | Compact margins, backend preview, source reference and visibility switches |
| `frontend/src/components/work-order-margin.css` (new) | Scoped desktop grids/mobile cards and 44px paired controls |
| `frontend/src/components/WorkOrderPricingPanel.jsx` | Same Draft editor, restoration, explicit legacy conversion, simplified vendor view, re-offer link |
| `frontend/src/pages/SubcontractWorkOrderDetail.jsx` | Remove repeated scope section for margin orders; preserve legacy/operational views |
| `frontend/src/utils/workOrderPricing.js` | Margin-only payload and saved-state restoration; retain legacy helpers |
| `backend/outsourcing/test_margins.py` (new) | Calculation, privacy, transparency, PDF, snapshot, stale-save and rollback regressions |
| `frontend/src/utils/workOrderMargins.test.mjs` (new) | Read-only-source payload and complete margin/permission restoration |
| `backend/qa/work_order_margin_verification.py` (new) | Native Python Playwright end-to-end verification on isolated test data |
| `docs/previews/work-order-margins/` | 25 screenshots, browser result JSON, sample PDF and PDF rendering |
| `docs/work-order-simplification-2026-10-10.md` | This audit, compatibility assessment, results and pending plan |

Other dirty quotation, terminology, mobile and QA files predated this task and were not part of this implementation. No Jobs or Work Schedules code was changed.

## Database and API compatibility

No migrations or new database fields/models. `makemigrations --check --dry-run` reported **No changes detected**. All existing relations/status values remain.

The existing create and atomic Draft update endpoints accept the additive `pricing_input.margin_mode` path. The legacy rate/discount API remains available for legacy records, while already-converted margin Drafts reject legacy financial payloads. New preview endpoints:

- `POST /api/outsourcing/work-orders/pricing-preview/`: authenticated main-contractor calculation, no database write.
- `GET /api/outsourcing/work-orders/{id}/open-preview/`: owner/admin-only safe projection, no publication.

New representation fields are additive: `site_details` and `pricing_adjustment`. Consumers of new margin orders must retain decimal strings and use persisted amounts/totals rather than recomputing from a rate rounded to two decimals. Existing historical price values and API field names are preserved.

## Executed verification

| Check | Result |
| --- | --- |
| Broad Django suite: `manage.py test outsourcing quotations.test_grouped_specifications quotations.test_identity_snapshot --noinput` | **86 passed**, normal test migrations. Executed before final small snapshot/validation refinements |
| Focused margin suite after identifier/privacy hardening | **9 passed** |
| Final margin + legacy pricing suites: `manage.py test outsourcing.test_margins outsourcing.test_pricing --noinput` | **17 passed**, 91.095 seconds, including legacy rate/discount API compatibility |
| Final custom service/product/brand snapshot regression | **1 passed**, 5.279 seconds |
| Frontend margin, legacy pricing, quotation pricing and grouped Draft integration suites | **16 passed**, zero failures |
| Scoped oxlint on changed React/JS files | Passed, exit 0 |
| Vite production build | Passed, 2,131 modules; final build 21.75 seconds |
| `makemigrations --check --dry-run` | No model changes; existing development-email warning |
| Native Chromium Playwright full workflow | **1 end-to-end test passed**, final screenshot-normalized run 44.995 seconds, isolated temporary Django test database |
| Responsive checks | 360, 390, 430, 768 and 1440px; document width equals viewport, no page errors |
| PDF | Generated values matched persisted payable; extracted text excluded original rate/private address by default; optional transparency/contact PDF covered by backend tests |
| Python compilation and scoped Git whitespace check | Passed |

Browser sequence: full import → mixed line percentage/fixed → Save Draft → reopen → overall percentage/fixed → injected failed save → successful save → reopen → PDF → explicit issue → clipboard sharing → recipient login → Accept. Exactly one create request; edits/calculation previews caused no implicit Draft save. The three PATCH attempts include one intentionally rejected request and two successful explicit saves.

Browser figures: mixed 15% + fixed INR 10 = payable **7,635.51**; overall 10% = **8,080.96**; overall fixed INR 100.01 = **8,878.83**. Backend tests additionally cover GST included/extra, cent allocation, stale 409, injected atomic rollback, malformed IDs, unauthorized recipient preview access, rejection/re-offer and immutable issued identity.

No failures remain in the completed relevant checks. The older browser script expecting editable rate/discount controls was interrupted after an accidental invocation; it is not reported as passing. The new margin browser runner replaces that obsolete UI expectation. Existing React test-renderer deprecation messages are unrelated to this change.

### Screenshots and PDF

- [Desktop margin editor](previews/work-order-margins/create-mixed-margins-1440.png)
- [360px margin editor](previews/work-order-margins/create-mixed-margins-360.png)
- [360px controls and Save actions](previews/work-order-margins/create-actions-360.png)
- [390px margin editor](previews/work-order-margins/create-mixed-margins-390.png)
- [430px margin editor](previews/work-order-margins/create-mixed-margins-430.png)
- [768px overall Draft editor](previews/work-order-margins/edit-overall-margin-768.png)
- [Recipient mobile view](previews/work-order-margins/recipient-private-view-360.png)
- [Vendor PDF](previews/work-order-margins/vendor-work-order.pdf) and [render](previews/work-order-margins/vendor-pdf-page-1.png)
- [Machine-readable browser results](previews/work-order-margins/results.json)

Images were inspected, including the fixed `₹` selector, mobile bottom actions and rendered PDF. Full-page screenshots include existing floating navigation at its current viewport position; dialog controls can be scrolled into view and remain reachable.

## Preserved functionality

Existing Draft/Send/Accept/Decline/Withdraw and later operational status actions, recipient connection/role checks, assignment, wages, invoices, payments, additional work, corrections, completion and event history remain. Legacy scope-request preparation remains a separate existing path. Accepted agreements stay locked; this change does not introduce an accepted-agreement price rewrite. Existing explicit quote supersession/revision structures are retained.

## Pending phase and deployment limits

1. **Open Platform publish/apply integration:** reuse existing Jobs/JobApplication, but introduce a deliberately reviewed nullable Work Order/revision association and explicit vendor-only listing projection. Authorize owner publication, eligible applicant access and interest actions; freeze published scope/rates, use city/general locality only, and exclude personal/exact-location data independently of recipient flags. Publishing must be idempotent and must never change/cancel a selected vendor's agreement. No schema or permission change for this phase has been implemented; the publish control is visibly disabled/pending.
2. **Accepted amendments:** any change to an accepted agreement needs a separately approved amendment/revision flow. The existing accepted document remains read only. Re-offer after rejection creates another independent Draft and preserves the rejected offer; a new cross-offer history model was not introduced.
3. **Sharing channels:** authenticated clipboard recipient links were browser-tested. Native OS share-sheet targets, actual WhatsApp/email delivery and delivery analytics were not executed or added. Existing issue events remain the available recorded events.
4. **Environment coverage:** tests ran on local SQLite test databases and desktop Chromium, not production PostgreSQL, physical phones/native browsers or a production deployment. Full application lint and unrelated suites were not represented as tested.
5. **Review before rollout:** confirm consumers handle exact decimal-string vendor rates and approve the intentional legacy Draft conversion behavior. No automatic record conversion, deployment or production data changes were made.

## Completion matrix

| Feature | Implemented | Tested | Pending |
| --- | --- | --- | --- |
| Complete read-only quotation import/snapshot | Yes | Backend + browser | None in implemented path |
| Compact per-line percentage/fixed margins | Yes | Backend + browser at five widths | None |
| Exclusive overall percentage/fixed margins | Yes | Backend + browser | None |
| Exact allocation, derived rates, existing GST rules | Yes | Backend + persisted PDF/browser totals | Production PostgreSQL run |
| Explicit atomic Draft save/reopen/edit | Yes | Backend rollback/stale + browser failure/restoration | None |
| Duplicate-create guard | Reused | Existing backend regression + browser single-create | None |
| Vendor privacy and optional transparency | Yes | API + PDF; default privacy in browser | Native delivery channels |
| Independent precise pin/address/contact permissions | Yes | Backend combinations + PDF; saved switches/UI | Physical-device map opening |
| Five-column vendor preview/PDF | Yes | Generated/extracted/rendered PDF + browser | Long multi-page document stress check |
| Existing explicit issue/accept/reject | Reused | Browser issue/accept; backend rejection/status locks | None |
| Another vendor after rejection | Yes, independent offer | Backend re-offer/history preservation | Browser re-offer scenario |
| Historical quotation/Work Order preservation | Yes | Legacy/backend tests; local #7 read-only audit | No bulk conversion intended |
| Accepted agreement amendments | Existing read-only protection preserved | Status-lock regression | New controlled amendment UX |
| Open Platform private-data-free projection | Yes, owner-only preview | Backend, including all recipient flags enabled | Publication/applicant integration |
| Marketplace publication/eligible interest | No | Not claimed | Separate Jobs integration phase |
| Responsive premium UI | Yes | 25 screenshots, five widths, inspected images | Physical-device/browser diversity |

This completes the implemented contractor margin/Draft/vendor-document workflow. It does not claim the requested Open Platform publication or a new accepted-amendment flow is production-ready.
