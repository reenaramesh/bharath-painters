# Consolidated project finance implementation plan

> **For agentic workers:** Execute this plan task by task with review checkpoints.

**Goal:** Show customers and contractors one consistent ledger for accepted quotation projects, their payments, remaining balances, and receipts.

**Architecture:** Extend the existing customer finance response with access-scoped project rows and add a contractor-only customer finance endpoint using the same serializer/accounting helper. Reuse customer invoices, contractor customer details, and existing receipt PDF endpoints.

**Tech Stack:** Django REST Framework, Django ORM, React, React Router, shared Bharath UI components.

---

## Files and responsibilities

- `backend/billing/views.py`: project-ledger accounting, customer endpoint extension, contractor endpoint and access scope.
- `backend/billing/urls.py`: contractor customer finance route.
- `frontend/src/pages/CustomerInvoices.jsx`: customer project summary and payment history.
- `frontend/src/pages/CustomerDetail.jsx`: contractor account summary link and account snapshot.
- `frontend/src/pages/CustomerProjectAccount.jsx`: contractor's customer-scoped project and receipt ledger.
- `frontend/src/App.jsx`: contractor account route.
- `frontend/src/config/navigation.js`: customer finance label/entry if the existing item should be renamed.
- `frontend/src/pages/finance-pages.css`: responsive ledger styling.
- `docs/specs/2026-10-14-consolidated-project-finance-design.md`: source design and accounting rules.

## Task 1: Backend project ledger

- Add a shared helper that returns project rows and permission-safe receipt rows from the customer's accepted quotations, confirmed advances, ProjectReceipt records, completed-project invoices, and InvoicePayment records.
- For projects with a completed non-cancelled invoice, use only invoice total and its ledger payments; exclude copied quotation/advance invoice-payment notes from the receipt list when their original receipt rows are already included. For active accepted projects without a completed invoice, use the accepted quotation total and sum the distinct quotation receipts and confirmed advances.
- Keep each row's `quotation_id`, quotation number, project/property name, status, amount, paid amount, balance, invoice metadata, and receipt references/download URLs. Return money as Decimal-compatible API values.
- Extend `/billing/customer-finance/` with `projects` and project totals filtered by the current property/payment/invoice permissions. Preserve its existing `total_billed`, `total_paid`, `balance_due`, receipt behavior, and permission response.
- Add `/billing/customers/<customer_id>/project-finance/` for contractors. Require an authenticated contractor and a connected customer relationship. Scope quotations, invoices, and receipts to that contractor and customer only.

## Task 2: Customer portal ledger

- Extend `CustomerInvoices` summary and project list to use the `projects` response field and show active quotation balances alongside completed invoices.
- Avoid adding the old invoice summary to the new project summary; retain invoice document controls and the consolidated receipt list.
- Provide distinct empty states for no accepted projects and no receipts. Preserve current retry/error handling and property filters.

## Task 3: Contractor customer account

- Add a project-account panel and link on contractor `CustomerDetail`, using only the customer id in the route.
- Add a focused page that calls the new endpoint and presents the same totals, per-project balances, quotation/invoice links, and receipts as the customer view.
- Register a contractor-only route and preserve the customer-detail back link.

## Task 4: Review and verification

- Review access scopes for customer, secondary property contacts, unrelated contractors, disconnected customers, and property filters.
- Run `frontend` lint and production build; run Django system checks and inspect migration state. Do not add a database migration.
- Manually inspect the final customer and contractor pages at mobile and desktop widths if a browser surface is available.
- Confirm no changes to unrelated user work in the already-dirty workspace.
