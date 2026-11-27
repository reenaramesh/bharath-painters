# Quotation workflow audit

Date: 10 October 2026. Scope: contractor creation, draft editing, customer responses and revisions, work scheduling, completion, final invoicing, PDF and sharing.

This is a source-code and automated-test audit. Browser interaction, mobile screenshots, live delivery and production data were not verified. No application behavior was changed for this audit.

## Current process

1. A verified contractor selects a connected customer and a property belonging to that customer.
2. Creation supports a saved Area Calculation or a manual/lump-sum quotation. Measured work supports grouped paint areas, special walls and general services.
3. The builder selects services/products, quantities, units, descriptions, coats and rates. It checks incomplete and duplicate measured work, and previews the quotation.
4. Saving creates a DRAFT. The server calculates totals, discount and GST. PDF preview creates temporary records inside a transaction and rolls them back.
5. Sending requires a DRAFT and an eligible customer connection. The server marks it SENT, records sent_at, activates a customer account when needed and creates a portal notification. WhatsApp/email/copy-link sharing is a separate user action.
6. The customer can approve or reject SENT/VIEWED quotations. Change requests require a note and are also permitted after acceptance, scheduling and work start, subject to property permissions.
7. A change request preserves the previous quotation and clones its rooms/items into a new numbered DRAFT revision. The contractor edits and resends that revision; the customer responds to the latest submitted version.
8. Acceptance leads to a proposed work schedule. Starting work requires a confirmed schedule, confirmed advance, at least one applicator and a start date that has arrived.
9. Work progresses to IN_PROGRESS and COMPLETED. A final invoice requires a completed project; invoice creation changes the quotation to CONVERTED and records applicable advances/receipts.

## Findings, in priority order

### 1. Edit and Delete are offered for preserved quotations

**Confirmed mismatch in code.** `frontend/src/pages/QuotationDetail.jsx:310` offers Edit for every status except REVISION_REQUESTED. Delete is also shown without a draft-only condition. `backend/quotations/serializers.py:1381` rejects updates to every non-DRAFT; `backend/quotations/views.py:5709` rejects deletion of submitted versions. The user can spend time editing a sent/accepted/completed quotation and encounter a rejection on save.

Recommended change: show Edit/Delete only for drafts. Submitted quotations should show View and, where supported, an explicit revision action. Direct edit URLs must show a read-only explanation before accepting changes.

### 2. The legacy editor offers status changes that cannot be saved

**Confirmed mismatch in code.** `frontend/src/pages/QuotationEdit.jsx:565` offers SENT, ACCEPTED, REJECTED and other statuses. `backend/quotations/serializers.py:1350` makes status read-only. Selecting a different status does not perform its associated workflow and the backend ignores it.

Recommended change: remove the editable status field. Send, approve, reject, cancel and invoice conversion must remain distinct actions with their own validation and permissions.

### 3. Editing uses two separate saves

**Confirmed request sequence; failure consequences need a targeted regression test.** Both `QuotationEdit.jsx:260` and `GroupedQuotationDraftEditor.jsx:38` save room selections first, then PATCH the quotation. Room sync removes deselected rooms before the final PATCH. If PATCH fails, the room change has already committed. The serializer update also lacks the atomic decorator used by its create method, and writes fields/items sequentially.

Recommended change: one atomic draft-update request covering rooms, line items, metadata and totals. Failed validation must leave the previous draft intact.

### 4. Quotation validity is displayed but approval does not enforce it

**Confirmed absence in the inspected customer action handler.** `CustomerQuotationActionView` checks status, ownership, permissions and latest revision, but does not check valid_until. Expiry is a model status and a displayed field; no automatic quotation-expiry transition was found in the backend search.

Recommended change: define the expiry policy, enforce it on submission/response, and give users an explicit renew/revise path.

### 5. Creation rules differ between the two API entry points

**Confirmed difference in code.** `QuotationCreateView` calls the billing quotation-limit guard, while `QuotationListCreateView.perform_create` does not. Both routes can create quotations. The builder uses the guarded `/create/` route, but consistent rules should not depend on which API route a client uses.

Recommended change: share a single creation service and permission/limit checks across both routes.

### 6. The pending-connection draft message contradicts creation rules

**Confirmed mismatch in code.** The detail screen says a quotation can be a private draft while a connection is pending. Serializer validation and both creation endpoints require CONNECTED. This message may apply to an existing draft whose connection later changes, but it is not an available new-draft workflow.

Recommended change: decide whether pending customers may have private drafts, then align creation rules and explanatory text with that decision.

### 7. Revision requests lack a dedicated list filter

**Confirmed in the quotation list.** REVISION_REQUESTED is absent from both the summary controls and status dropdown, although the model and detail screen support it. Such records remain visible under All, but contractors cannot directly filter work needing revision. CONVERTED quotations are intentionally excluded by default.

Recommended change: add Needs revision, and a separate archived/invoiced history view if completed quotation history should be discoverable here.

### 8. Historical contractor details change

**Reproduced by an existing backend test.** `test_submitted_quotation_keeps_historical_master_and_profile_values` fails because the contractor company name becomes `Changed Contractor` rather than the saved `Quotation Contractor Co`. `QuotationSerializer.get_contractor_details` prefers the current profile over the quotation snapshot whenever the profile exists. Customer and line snapshot assertions preceding this check passed.

Recommended change: define a consistent document policy. Submitted quotation versions should show their saved commercial identity; draft screens may deliberately use current profile data. Verify contractor detail, customer portal and PDF presentations together.

## Existing safeguards

- Contractor ownership, verification, connected-customer, property and measurement ownership checks exist.
- Customer actions use property-level permissions and reject responses to older submitted revisions.
- Customer revision creation is atomic and locks the quotation.
- Old commercial versions are preserved. Approval of a later version migrates the previous schedule/receipts and restores the appropriate work status.
- PDF preview rolls back temporary draft creation.
- Invoice creation locks the quotation and reuses its existing invoice on repeated requests.
- Quotation deletion is restricted to drafts and uses soft deletion with an action log.

## Recommended new process

Use one visible sequence: **Customer & property → Measurement or lump sum → Services & specifications → Rates & totals → Review → Save draft → Send → Customer decision → Schedule → Execute → Complete → Invoice.**

Drafts use one editor and an atomic Save. Sent versions are read-only. A revision is an explicit new draft version with the previous version available for comparison; resending and customer approval are mandatory before treating revised prices as agreed. Edit should never silently change customer approval or operational status.

Implement in this order:

1. Align Edit/Delete visibility and direct editor access with draft-only backend rules; remove the status dropdown.
2. Make draft saving atomic and add regression coverage for failed saves.
3. Align creation rules, quota guards, revision filtering and validity handling.
4. Add a clear step indicator, save/error feedback, revision comparison and pending-action labels.
5. Exercise the complete flow for contractor and customer accounts on desktop/mobile, including failures and denied access.

## Verification

Frontend command: `node --test --test-isolation=none src/utils/groupedQuotation.integration.test.mjs src/utils/groupedQuotationDraft.test.mjs src/utils/groupedQuotationDraft.integration.test.mjs src/utils/quotationMeasurementTables.test.mjs`.

Result: **10 tests passed**. These cover grouped API fields, workspace rates/master IDs, draft restoration, persistent line IDs, repeat editing, room labels and measurement presentation. React emits its test-renderer deprecation notice.

Backend command: `manage.py test quotations.tests.QuotationApiTests jobs.tests --noinput --verbosity 1`, with DATABASE_URL forced to temporary in-memory SQLite.

Result: **25 tests ran: 15 passed, 10 failed.** Django system checks passed.

- Eight quotation failures encounter the CONNECTED-customer prerequisite. `QuotationApiTests.setUp` creates a customer/property but does not create a connected relationship. These tests need current fixtures before they can establish end-to-end quotation correctness; do not weaken the production connection rule merely to make them pass.
- One quotation test reproduces the historical contractor-company-name problem described above.
- One jobs test fails because painter-to-contractor messaging returns 403 instead of the expected 200. That failure is outside this quotation audit's main scope.

The suite is not green. Draft creation/edit/revision/PDF validation cannot be reported as fully passing on the basis of this run. The frontend tests do not replace those backend checks.

Not verified: actual browser flows, WhatsApp/email delivery, full PDF visual layout, production PostgreSQL concurrency, expiry behavior under a defined business policy, and all possible failed-save scenarios. Passing existing tests does not resolve the findings above.
