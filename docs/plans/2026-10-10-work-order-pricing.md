# Contractor Work Order pricing plan and baseline audit

## Existing implementation

`outsourcing.SubcontractWorkOrder` already links an exact customer quotation and two contractors. Scope snapshots copy selected descriptions/quantities/units with zero customer rates. `SubcontractQuote` and `SubcontractQuoteLine` hold independent recipient pricing; the main accepts proposals. Existing transitions support sending, recipient acceptance/decline, work and billing. The frontend offers selected scopes and immediately sends them; it lacks main-priced Draft preparation, material modes, discounts, Edit Draft pricing and Work Order PDF.

Current privacy guards hide scope rates and unconfirmed historical totals from recipients. Original quotation APIs are owner-filtered. Preserve this legacy scope-offer/proposal behavior.

## Authorized design

- Add a separate priced-Draft path inside the existing Work Order flow. Require an approved saved source revision, connected recipient and unique selected source lines. Do not mutate that quotation.
- Reuse Work Order scopes and subcontract quote/quote-line records for agreed values; no duplicate pricing-line model. Add optional material/pricing/snapshot fields with reversible, additive migrations and legacy defaults.
- Share one Decimal discount/GST calculation helper with customer quotations, keeping existing rounding/tax behavior. Reuse the frontend quotation pricing helper.
- With Material starts from saved selling rates. Without Material requires explicit labour rates or an owner-selected percentage adjustment; keep the adjustment and all selling references in owner-only private data.
- Recipient API/portal/PDF use a strict public projection: work/specification snapshots and agreed quantities/rates/discounts/totals only. Hide priced Drafts until sent. Keep source links pinned and enforce Draft-only edits server-side.
- Reuse send/recipient acceptance transitions and existing approved subcontract quote integration for billing; legacy proposals remain unchanged.
- Provide saved Draft edit, review/PDF and authenticated sharing links; no external messages or deployments.

## Execution / verification

- [x] Baseline outsourcing tests; failing tests for pricing, labour requirements, privacy, pinned source, atomic rollback and permissions.
- [x] Extract unchanged shared quotation totals; add reversible fields and model/API pricing workflow.
- [x] Add create/edit pricing UI with private reference separation and explicit Save/Send.
- [x] Add public-only Work Order PDF and sharing integration.
- [x] Verify discounts/calculations, restored Drafts, source immutability and recipient role/PDF access.
- [x] Run relevant existing/new backend/frontend tests, build/lint and isolated browser checks; report exact files and limits.

Checkpoint: `refs/checkpoints/work-order-pricing-2026-10-10`. No destructive migrations or unrelated module redesigns. Only apply local schema changes after verifying the database is a workspace-local SQLite file and taking a backup; external databases require approval.
