# Contractor Work Order pricing — delivery report

Implemented and verified locally on 10 October 2026. This is a separate priced-Draft path in the existing outsourcing workflow. Existing scope offers and recipient quotation proposals remain available. No deployment or historical customer quotation modification was performed.

## Corrected workflow

Open **Outsourced & Received Work → Send work → Priced Work Order Draft**. Choose an approved saved customer quotation revision, a connected subcontractor and the saved lines to subcontract. Accepted, scheduled, in-progress, completed and converted source quotations are eligible; unapproved sources are rejected by the backend.

**With Material** starts with the source rates, which the main contractor can edit. **Without Material** starts with empty labour rates and requires either explicit labour-only rates or an explicit percentage of each original selling rate. Switching modes does not silently copy selling prices into labour rates. The percentage adjustment is private.

Choose either line-wise or overall discounts, with percentage/fixed reductions. These modes are exclusive, matching the customer quotation engine. Set the Work Order's own GST treatment; customer discounts and tax settings are not automatically copied. Save the independent Draft, reopen and edit it, preview/download its PDF, then explicitly send it. The recipient opens an authenticated link and accepts or declines through the existing Work Order actions.

## Feature results

| Feature | Previous issue | Correction | Files changed | Test result |
|---|---|---|---|---|
| Approved source revision | Existing scope offers were not a main-priced quotation workflow | Pin the quotation FK, revision/reference and unique selected item IDs; do not switch to a newer revision | `outsourcing/views.py`, `pricing.py`, `models.py` | Passed approval, duplicate selection and source immutability tests |
| Work/material snapshots | Scope request did not carry independent agreed financial terms | Copy descriptions, quantities, units, service/product/brand, features, coats, primer, colour and room/surface descriptions into Work Order snapshots | `outsourcing/pricing.py`, `models.py`, `serializers.py` | Passed two-material-line/specification/PDF tests; arbitrary source financial metadata excluded |
| Material modes | No main contractor pricing choice | Editable original starting rates with material; required labour rates or chosen percentage without material | `WorkOrderPricingFields.jsx`, `workOrderPricing.js`, `outsourcing/pricing.py` | Passed backend/helper/browser checks, including 50% of 987.65 = 493.82 |
| Discounts and GST | Legacy subcontract quotes used gross lines plus a manual tax amount | Reuse one Decimal discount/GST engine and existing frontend calculator; preserve legacy calculation when new pricing is absent | `quotations/pricing.py`, `serializers.py`, `outsourcing/models.py`, pricing UI/helpers | Passed line/overall percentage/fixed, caps, GST extra/included and mixed-line cases |
| Independent payable | Source prices must not become the recipient's price document | Store agreed prices in existing subcontract quote/line models and synchronize the Work Order payable | `outsourcing/pricing.py`, `models.py`, `workflow.py` | Passed totals and recipient acceptance tests |
| Confidentiality | Owner reference prices must never appear in recipient data | Owner/admin-only `private_pricing`; public specification allowlist; recipient API/PDF expose agreed values only | `outsourcing/serializers.py`, `pricing.py`, `pdf.py`, `views.py` | Passed owner/recipient/customer/employee permissions and nested JSON/PDF privacy checks |
| Draft editing | No main-priced Draft restoration/editor | Restore mode, selected scopes, rates, discounts, adjustment, GST and metadata; only main contractor can edit a priced Draft | `WorkOrderPricingPanel.jsx`, `SubcontractWorkOrderDetail.jsx`, `views.py` | Passed Save → Reopen → Edit → Save → Reopen; recipient/Sent edits rejected |
| Atomic saves | Independent metadata and line changes could diverge | Validate before replacing selected lines; transaction, row lock and `expected_updated_at`; retain stable scope/price-line IDs | `outsourcing/views.py`, `pricing.py` | Passed stale 409 and late-write rollback, including title, amount, line rate and timestamp |
| Creation retries | A lost create response could produce a second Draft | Optional UUID creation token; browser retains it; backend returns the original pinned Draft for a retry | `CreateSubcontractOffer.jsx`, `outsourcing/views.py`, `pricing.py` | Passed same-token retry and identifier preservation |
| Explicit send/acceptance | Existing scope-only creation immediately sent an offer | Priced creation saves Draft only; explicit existing send/accept actions synchronize the agreed price document | Create/detail pages, `outsourcing/workflow.py`, `views.py` | Passed browser send/accept and backend price-document status tests |
| PDF and sharing | No Work Order PDF endpoint | Authenticated agreed-value PDF, existing PDF preview/download/share host, native share or clipboard recipient link | `outsourcing/pdf.py`, `urls.py`, `views.py`, `WorkOrderPricingPanel.jsx` | PDF text and rendered page checked; authenticated preview and clipboard URL passed |
| Responsive UI | No priced Draft editor | Reuse existing cards, fields, financial controls and navigation warning | New pricing components and existing create/detail pages | Browser workflow passed at 360, 390, 430, 768 and 1440px; no page overflow |

Backend paths in the table are relative to `backend/`; frontend components/pages/helpers are relative to `frontend/src/`.

## Verification executed

- **110-test backend regression run passed**, using normal Django migrations: `outsourcing`, `quotations.test_phase3_blockers`, `quotations.test_grouped_specifications`, `quotations.test_draft_repair`, `quotations.test_phase3`, `quotations.test_identity_snapshot`, `quotations.test_drafts_submission`.
- **Final 8 focused Work Order tests passed**, using normal migrations: `outsourcing.test_pricing`. This rerun covers the final additions, including mixed material lines, private surface metadata projection, creation retries, fixed/percentage discounts, GST, role restrictions and rollback. Some tests overlap the 110-test run; the counts are not additive unique coverage.
- **34 frontend tests passed** across Work Order pricing, legacy scope offers, quotation pricing, grouped Draft/workspace integration, quotation Draft permissions, special-wall allocation, submission handoff and unsaved navigation.
- **Native Python Playwright audit passed** against an isolated Django test database. The local Vite frontend's API requests were routed exclusively to that test server. Synthetic fixtures were not created in the saved database.
- Browser flow: approved saved source → selected work → material rate → line percentage discount → Save Draft → reopen → labour adjustment/direct rates → fixed line/overall percentage controls → overall fixed discount → injected save failure retains edits → successful save → reopen → PDF → explicit Send → copied authenticated recipient link → recipient privacy/read-only check → acceptance.
- **20 screenshots** captured across the five widths for creation, private labour editing, saved Draft and recipient agreed pricing. Every capture's document width equals viewport width. Representative mobile/desktop states and the rendered PDF were visually inspected.
- Final production build, targeted `oxlint`, Python compilation, scoped `git diff --check` and outsourcing migration consistency check passed. Django's local system check reports the existing development-only OTP email backend warning; it is unrelated to Work Order pricing.

Earlier checks found and corrected duplicate source selections and a PDF string-format syntax incompatible with this project's Python 3.10 runtime. Test-only assertions were corrected for restored decimal strings and the existing quotation permission response (403). An initial regression command referenced three nonexistent test modules and failed discovery; the corrected 110-test command above passed. An initial ESLint invocation was inapplicable to this oxlint project; final lint used the repository's own script. No remaining failing test is known in the executed relevant checks.

## Database and API compatibility

Additive migration: `backend/outsourcing/migrations/0002_subcontractquote_pricing_and_more.py`. Eight optional/defaulted fields were added to existing Work Order, scope, subcontract quote and quote-line models. No new pricing-line model, quotation migration or data rewrite was introduced. Existing records retain blank material mode/empty pricing and their original proposal/tax behavior.

The migration was applied **only to workspace-local `backend/db.sqlite3`**, after verifying the resolved path, checking that no unrelated migration was required and taking a SQLite backup:

`backend/.qa-temp/pre-work-order-pricing-20261010-114315.sqlite3`

All **57 quotation tables** retained identical content hashes before and after migration. [Migration evidence](previews/work-order-pricing/local-migration.json).

API additions:

- Existing `POST /api/outsourcing/work-orders/` accepts optional `material_mode`, `pricing_input`, unique `quotation_item_ids` and UUID `creation_key` for priced Drafts. Existing scope-offer requests remain unchanged.
- `PATCH /api/outsourcing/work-orders/{id}/draft-pricing/` atomically saves agreed pricing and editable metadata, requiring the saved `expected_updated_at` token. Source revision and parties are immutable. Stale saves return 409.
- `GET /api/outsourcing/work-orders/{id}/pdf/` uses the same party permissions and public agreed values. Priced Drafts are hidden from recipients until sent.
- Read responses add material mode, public agreed price document and source revision number. `private_pricing` is omitted entirely for recipients. Owner/admin access follows the existing privileged access rules.
- New priced documents use Work Order send/accept/decline actions; legacy recipient proposal/decision routes reject attempts to alter these documents. Legacy orders continue using those proposal routes.

Checkpoint before Work Order edits: `refs/checkpoints/work-order-pricing-2026-10-10` (`feaf6073583222f96ecad64c97b5332a5cc92a40`). The normal branch and pre-existing user changes were preserved.

## Exact source/report files changed for this task

| File | Purpose |
|---|---|
| `backend/quotations/pricing.py` | Shared existing Decimal discount/GST calculation |
| `backend/quotations/serializers.py` | Delegate quotation totals to the shared helper |
| `backend/outsourcing/models.py` | Optional agreed pricing/snapshot fields and compatible recalculation |
| `backend/outsourcing/migrations/0002_subcontractquote_pricing_and_more.py` | Additive schema fields |
| `backend/outsourcing/pricing.py` | Validation, explicit labour adjustments, private/public snapshots and atomic saves |
| `backend/outsourcing/serializers.py` | Public agreed totals/lines and owner-only selling references |
| `backend/outsourcing/views.py` | Approved source creation, retry tokens, Draft-only atomic edits, PDF and role guards |
| `backend/outsourcing/urls.py` | Draft pricing and PDF routes |
| `backend/outsourcing/workflow.py` | Synchronize send/accept/decline with the agreed price document |
| `backend/outsourcing/pdf.py` | Recipient-safe Work Order PDF |
| `backend/outsourcing/test_pricing.py` | Eight focused regression tests |
| `backend/qa/work_order_browser_verification.py` | Isolated browser flow and artifact capture |
| `backend/qa/apply_work_order_pricing_migration.py` | Guarded local migration, backup and quotation hash verification |
| `frontend/src/components/CreateSubcontractOffer.jsx` | New priced-Draft preparation alongside the existing scope offer |
| `frontend/src/components/WorkOrderPricingFields.jsx` | Material modes, private references and agreed pricing controls |
| `frontend/src/components/WorkOrderPricingPanel.jsx` | Public review, owner Draft edit, feedback, unsaved warning, PDF and sharing |
| `frontend/src/components/QuotationDiscountControls.jsx` | Optional document label, preserving existing quotation defaults |
| `frontend/src/pages/SubcontractWorkOrders.jsx` | Open the newly saved priced Draft |
| `frontend/src/pages/SubcontractWorkOrderDetail.jsx` | Agreed pricing view and prevent sending while editing |
| `frontend/src/utils/quotationPricing.js` | Reuse half-even cents for explicit labour percentage rates |
| `frontend/src/utils/workOrderPricing.js` | Initial/restored pricing state and validated agreed-only payloads |
| `frontend/src/utils/workOrderPricing.test.mjs` | Three frontend pricing/restoration tests |
| `docs/plans/2026-10-10-work-order-pricing.md` | Baseline audit and authorized design |
| This report | Delivery and compatibility evidence |

Generated evidence is in `docs/previews/work-order-pricing/`: `browser-results.json`, `local-migration.json`, `agreed-work-order.pdf`, `agreed-work-order-page-1.png` and `{create-private-pricing,edit-private-labour,saved-draft,recipient-agreed-pricing}-{360,390,430,768,1440}.png`.

## Remaining limits / later work

No remaining blocker was found for the implemented contractor pricing path. The entire repository test suite was not run; the relevant suites above were executed. Native device keyboards, native WhatsApp/email share targets, printing, very long/multilingual Work Order PDFs and actual cross-device delivery remain unverified. Clipboard sharing and authenticated recipient access were verified; no external message was sent.

Existing billing/team/additional-work modules were left intact and their backend outsourcing regressions passed. An anonymous public sharing token, e-signature workflow, new invoice design, cross-Work-Order allocation tracking and a Work Order commercial-identity history redesign were not added. Within each Work Order, selected source lines must be unique; repeat use across different Work Orders remains the existing allocation policy.

The requested quotation architecture/engine skills were not installed. Existing quotation calculations and repository components were reused directly, with installed premium UI, responsive QA, native Playwright testing, security/schema review and verification guidance where available.

## Evidence links

[Browser results](previews/work-order-pricing/browser-results.json) · [360px private creation](previews/work-order-pricing/create-private-pricing-360.png) · [390px labour Draft editor](previews/work-order-pricing/edit-private-labour-390.png) · [430px recipient view](previews/work-order-pricing/recipient-agreed-pricing-430.png) · [1440px recipient view](previews/work-order-pricing/recipient-agreed-pricing-1440.png) · [Agreed PDF](previews/work-order-pricing/agreed-work-order.pdf) · [Rendered PDF](previews/work-order-pricing/agreed-work-order-page-1.png).
