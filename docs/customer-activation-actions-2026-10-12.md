# Compact customer activation actions ? 12 October 2026

The Customers directory now places **green dot + Active** or **orange dot + Resend** immediately before Call and WhatsApp in one action row. These are account activation indicators, not online/delivery indicators. The inactive Resend control still opens the existing secure activation-sharing popup. Disabled accounts retain their disabled indicator and cannot resend. The detailed customer profile retains the full explanatory status labels.

Files changed for this refinement:
- `frontend/src/pages/Customers.jsx`: move activation status/resend into the action column; remove stacked status and separate resend row; keep existing handlers and disabled/request guards.
- `frontend/src/components/CustomerAccountStatus.jsx`: compact green/red dot status variant while preserving the full detail-page variant and recorded-use information.
- `backend/qa/customer_activation_verification.py`: short-label selectors, separate screenshot directory, and geometric assertions that Resend, Call and WhatsApp share a single line in the correct order.
- This report and evidence under `docs/previews/customer-activation-actions*`.

Verification:
- Customer activation utility regression: passed.
- Focused lint and diff whitespace check: exit 0.
- Production frontend build: passed, exit 0 (41.29 seconds).
- Final browser alignment, resend, clipboard and reopen regression: passed, exit 0 (76.883 seconds). Geometric checks confirmed that Resend, Call and WhatsApp share one line with Resend on the left at 360, 390, 430, 768 and 1440px. No horizontal overflow or page errors. Screenshots captured and mobile/desktop images inspected.

No backend, database, activation permissions, API contracts or sharing rules were changed. No deployment or push. Checkpoint: `refs/checkpoints/customer-activation-actions-2026-10-12` (`1d30082d69d810161e7e0b718c79b8970fa73aa2`).

Screenshots: `docs/previews/customer-activation-actions/inactive-list-360.png` and `docs/previews/customer-activation-actions/active-list-1440.png`; other viewport and sharing screenshots are in the same directory.

Font-size follow-up: the scoped `.crm-customer-activation-action` rule in `frontend/src/pages/crm-pages.css` makes Resend and Active both 11px, weight 500 and line-height 16px, overriding the general button font inheritance. Font-size assertions passed at all five widths; browser regression passed in 57.100 seconds, and the latest build passed in 30.01 seconds.
