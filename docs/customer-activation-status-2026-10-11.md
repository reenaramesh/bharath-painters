# Customer activation status and repeat sharing ? 11 October 2026

## Behaviour

Connected contractor customer records now show **Not activated**, **Account activated** or **Account disabled**, separately from CRM and connection statuses. Both the Customers directory and customer detail page provide an explicit **Resend activation link** action for inactive accounts. Contractors may prepare replacements repeatedly, then share through WhatsApp, SMS or Copy Link. Closing the popup does not mark a link delivered or an account activated. Reopening Customers retrieves the saved account state.

The existing account-provisioning and share-link endpoints are reused. Old and legacy connected contacts can still obtain their permanent customer ID through the existing provisioning operation. Double clicks are guarded while requests are pending. Replacement links invalidate earlier tokens according to the existing security rules. Already activated accounts keep their passwords and do not receive activation links. Disabled accounts cannot generate share links.

**App activity recorded** appears only when an activated, enabled connected customer's existing last-login or messaging-activity record provides evidence. This is not an online indicator. Absence of the label does not mean the customer has never used the app. WhatsApp delivery/read receipts are not available through the existing external sharing handoff.

## Exact files for this task

Application:
- `backend/quotations/serializers.py`: additive, read-only `account_status` and `has_app_activity` response indicators, only for connected contractors.
- `backend/quotations/views.py`: reject share-link generation for disabled portal accounts.
- `frontend/src/pages/Customers.jsx`: visible directory status and resend action; busy guards; refresh after closing sharing and when returning to the tab; reusable sharing dialog.
- `frontend/src/pages/CustomerDetail.jsx`: same status, repeat activation sharing and error feedback.
- `frontend/src/components/CustomerAccountStatus.jsx`: shared semantic status badge and optional recorded-use indicator.
- `frontend/src/components/CustomerActivationShare.jsx`: shared WhatsApp/SMS/clipboard dialog, link expiry/replacement guidance, copy errors, native modal keyboard focus and busy-state protection.
- `frontend/src/utils/customerActivation.js`: consistent status interpretation, excluding unconnected saved contacts and connection-pending records.

Tests and QA:
- `backend/quotations/test_customer_activation_status.py`: inactive-to-active/disabled indicators, repeated sharing, connected-only activity visibility and unauthorized access.
- `frontend/src/utils/customerActivation.test.mjs`: account/CRM/connection distinctions, activity evidence and resend eligibility.
- `backend/qa/customer_activation_verification.py`: isolated Python Playwright list/detail/resend/copy/reopen/status and responsive checks.
- This report and generated evidence under `docs/previews/customer-activation*`.

## Verification

| Check | Result |
| --- | --- |
| Backend activation, secure links, saved contacts and connection regressions | 38 executed: 37 passed, 1 PostgreSQL-only concurrency test skipped on SQLite. Normal migrations ran against an isolated in-memory test database. |
| Frontend tests | 101 passed, zero failures. |
| Frontend lint | Exit 0; existing unrelated warnings remain. |
| Final build | Passed, exit 0; final build completed in 25.70s. Existing slow-plugin warnings remain. |
| Browser | Final isolated Playwright test passed in 52.164s, exit 0. List, detail and native sharing dialog checked at 360, 390, 430, 768 and 1440px; no page errors or horizontal overflow. Repeated resends, clipboard confirmation, detail-page sharing, reopening and active-account state passed. Keyboard focus stayed in the dialog. |

Backend tests include real email-OTP activation, legal consent and one-use token validation through the pre-existing secure-link regression tests. Browser activation status is switched using an isolated fixture; the browser does not send real WhatsApp/SMS/email messages or claim external delivery. All data used for verification is synthetic. Existing local application databases and customer accounts were not edited.

## Compatibility and boundaries

No models, status enums, API routes or migrations were changed. New response fields are additive; incoming account-status edits are not accepted as writable model fields. Pending/unrelated contractors do not receive the new account-use indicators. Customer relationship approvals, OTP security, token expiry, customer CRM statuses and existing profile data remain intact.

Checkpoint before editing: `refs/checkpoints/customer-activation-2026-10-11` (`286f4bb0cc888f8ab9e604653b233fc6eed9f93a`). The ordinary Git index was not staged. No push or deployment.

Evidence:
- `docs/previews/customer-activation-backend.log`
- `docs/previews/customer-activation-frontend.log`
- `docs/previews/customer-activation-build.log`
- `docs/previews/customer-activation-browser.log`
- `docs/previews/customer-activation/browser-results.json`
- 15 responsive list/detail/sharing screenshots plus `active-list-1440.png`.

Earlier verification attempts: one browser response wait timed out while code was changing; a later isolated test startup stalled and was stopped. The final instrumented stable run above completed successfully. No current functional test failures remain. PostgreSQL concurrency and actual external WhatsApp/SMS delivery remain unverified; the latter cannot be confirmed by opening a sharing URL. No blanket claim is made about unrelated workflows.
