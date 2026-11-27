# Contractor, Customer and Painter pre-push audit — 11 October 2026

**Recommendation: do not push as a completed, verified release yet.** Navigation and the focused quotation/Work Order browser workflows passed, but the broad backend gate is red. No production fixes were made during this audit.

## Executed results

| Check | Result |
|---|---|
| All frontend `*test.mjs` files under `src` | **100 passed, 0 failed**. |
| Backend accounts, quotations, jobs, outsourcing and billing | **446 executed: 413 passed, 25 failures, 7 errors, 1 skipped**. |
| Authentication API with normal password hashing | **15 passed**, clean runner exit 0. |
| Full frontend lint | Exit 0, **27 warnings, 0 errors**. |
| Production frontend build | Passed. |
| Role-visible navigation sweep | **76 routes**: 39 Contractor, 19 Customer, 18 freelance Painter. No unexpected API failures, blank pages, page errors or document horizontal overflow at 360px and 1440px. |
| Focused browser regressions | **8 checks passed**: role routes, quotation documents/customer actions, recovery, multi-vendor Work Orders, margins/PDF/privacy/acceptance, Work Order sorting, application popups and Paint Areas. |

The initial full backend run used normal password hashing but was stopped after a long delay. Diagnostic traces showed PBKDF2 hashing in test account setup. The completed broad run used a **test-process-only MD5 password hasher**; production configuration and permissions were unchanged. It ran normal migrations against an in-memory SQLite database. The separate authentication run retained normal hashing and migrations. A concurrent customer-creation test is skipped on SQLite because it requires PostgreSQL.

Backend evidence: `docs/previews/pre-push-backend-fast-test.log`, `pre-push-backend-failures.json`, and `pre-push-backend-auth-verified.log`. The normal broad run is incomplete and must not be described as passing. `pre-push-auth-diagnostic.log` records the hashing trace. Frontend evidence: `pre-push-frontend.log`, `pre-push-lint.log`, `pre-push-build.log`.

## Role/workflow coverage

| Role / workflow | Verified | Remaining concerns |
|---|---|---|
| Contractor dashboard and navigation | All 39 menu-visible routes loaded; permissions-based shortcut list retained. | Opening a page is not a complete mutation test of every module. |
| Contractor quotation Create/Edit | Grouped measurements, saved products/specifications, percentage/fixed discounts, explicit Draft saves, failed saves/retries, stale recovery, refresh and reopening. | Legacy property/measurement API tests have failures outside the focused quotation flows. |
| Contractor quotation documents | Send confirmation cancellation, one confirmed issue, revision editing, original totals preserved, preview/PDF values and authenticated sharing. | External WhatsApp/email delivery not exercised. |
| Work Orders | Single-window customer/property/revision selection, multiple vendors, exclusive allocations, compact line margins, overall percentage/fixed margins, independent Drafts, GST exclusive/inclusive, restoration, rejected-save retention and sorting. | No complete end-to-end Work Order-to-final-billing lifecycle was exercised in the browser. |
| Work Order recipient | Agreed totals and PDF, private original rates/address/pin hidden, issue/share/acceptance. | Derived rate text can display many decimal places; totals matched, but presentation can be refined later. |
| Customer portal | All 19 menu-visible routes; issued quotation/revision history, request revision, accept/decline confirmation, failed response/retry, matching PDF totals. | Signup, activation and property-sharing tests are red; contact approval policy needs reconciliation. |
| Painter | All 18 freelance menu-visible routes; assignments, jobs, availability, earnings, messages and settings pages loaded. | Messaging a job contractor before applying returns 403 although the job popup exposes Message. In-house Painter UI was not separately exercised; backend suite includes employment workflows. |
| Paint Areas / Service Master | Remaining surface/room selection balances, edit/save, saved master choices and Draft restoration passed in browser. | Legacy measurement fixtures omit connected-customer relationships; not all legacy compatibility discrepancies are resolved. |
| Popups | Customer, Property, Terms and Support forms retain input on outside clicks and declined close/Escape; failed save retains fields and successful save resets warning. | Persistent refresh/reopening recovery remains quotation-specific. |

## Confirmed findings and unresolved discrepancies

1. **Property-sharing denial crashes.** `backend/quotations/views.py:1864` raises `PermissionDenied`, but the module imports only `ValidationError` from DRF exceptions. Both unauthorized-share and non-primary-share tests raise `NameError`. This must return the intended denial response rather than a server exception.
2. **Rejected signup leaves a customer identity behind.** `CustomerSelfRegistrationTests.test_existing_other_role_is_rejected_without_creating_customer` finds a Customer row after rejecting an existing non-customer account. `backend/accounts/views.py` creates the Customer before the existing account role check; returning a 400 response does not itself roll back that write. Validate account eligibility before creating records, or explicitly roll back the rejected operation.
3. **Painter Message action disagrees with API eligibility.** `frontend/src/pages/Jobs.jsx:564` exposes Message before Apply. Its handler requests a conversation for the contractor, while `backend/quotations/views.py:3142` rejects contractors not connected to the painter's work. The regression expects a conversation before applying but receives 403. Align the supported contact flow without granting arbitrary private conversations.
4. **Property/measurement fixtures are behind connected-customer permissions.** `PropertyApiTests.setUp` creates contractor-owned Customer rows without a `ContractorCustomerConnection`. Many calls consequently return property-not-found or invalid-room errors. Repair fixtures first, then determine whether any remaining legacy/exterior/version API failures are production defects. Do not weaken production access checks.
5. **Invitation/contact policy and response expectations differ.** Tests expect an invitation `id`, tenant roles and denied approval; current flows may create pending property contacts, normalize roles and grant explicitly selected quotation approval. These mismatches need reconciliation against the intended policy. This audit does not declare them harmless or claim an authorization exploit.
6. **Activation/import/message-deletion assertions differ from current behaviour.** Activation now requires an email OTP; bulk-import outcomes, pending-contact save results and hard deletion of messages fail older assertions. Determine the correct compatibility expectations before changing either code or tests.

## Browser evidence and harness corrections

- `docs/previews/pre-push-role-audit/browser-results.json`: every route and its API/viewport observations. Resumed checks retained the earlier records. Previous selector failures are retained in `previous_failed_attempts`.
- `docs/previews/pre-push-quotation-phase4-final/`: 40 quotation/customer-action screenshots, PDF/response evidence and results JSON.
- `docs/previews/quotation-recovery/`: recovery and Draft restoration evidence.
- `docs/previews/work-order-single-window/results.json`: multiple-vendor allocations and atomic batch Draft save.
- `docs/previews/pre-push-work-order-margins/`: recipient privacy, PDF and acceptance evidence; 25 screenshots.
- `docs/previews/pre-push-work-order-list/`: five viewport screenshots and sorting results.
- `docs/previews/pre-push-paint-areas/`: 25 screenshots and master/room-balance checks.
- `docs/previews/application-popup-protection/`: 20 screenshots and dismissal/save-policy results.

Relevant screenshots were inspected, including customer issued quotation, Work Order recipient private view and remaining Paint Areas at mobile widths. Focused flows captured 360/390/430/768/1440px. The all-route sweep checked 360/1440px; it did not visually inspect every module at every intermediate width.

Initial quotation browser attempts hit a screenshot write error and a navigation timeout. The final run used a fresh artifact directory and DOM-content-loaded login navigation, then passed. The route sweep initially stalled on a capture; bounded viewport screenshots and request/navigation timeouts allowed it to finish. A profile page contains two `main` elements, which broke a strict test locator; the harness now selects the outer main. Nested main semantics remain an accessibility observation, not a claimed production fix.

## Audit changes and push scope

Only QA helpers/artifacts and this report changed during this audit:

- Added `backend/qa/pre_push_role_verification.py`.
- Added `backend/qa/pre_push_backend_verification.py` for clean logs/exit codes and isolated test media/settings.
- Updated the login wait condition in `backend/qa/quotation_phase4_verification.py`.
- Added logs, failure inventory and screenshots under `docs/previews/` plus this report.

No deployment, Git staging/push, migrations of the saved database, historical quotation changes or production data writes were performed. Keep these QA outputs separate from an application-only commit as requested earlier.

## Next gate

Fix the confirmed property-sharing exception and rejected-signup write, reconcile Painter pre-application messaging, update connected-customer fixtures, and resolve invitation/activation/import/deletion expectations. Rerun the 32 failing cases and then the broad backend gate. PostgreSQL concurrency and real outbound WhatsApp/email/SMS, payments and QR camera hardware remain outside this isolated audit.

## Exact backend failures

The table below is generated from the executed broad suite; the full traceback and payload details remain in the log and JSON inventory.

| Result | Test |
|---|---|
| ERROR | `test_expired_invitation_cannot_be_previewed_or_accepted (quotations.test_property_contacts.PropertyInvitationApiTests)` |
| ERROR | `test_invitation_acceptance_creates_contact_and_audit (quotations.test_property_contacts.PropertyInvitationApiTests)` |
| ERROR | `test_non_primary_contact_cannot_invite (quotations.test_property_contacts.PropertyInvitationApiTests)` |
| ERROR | `test_other_account_cannot_accept_and_primary_can_revoke (quotations.test_property_contacts.PropertyInvitationApiTests)` |
| ERROR | `test_unauthorized_user_cannot_search_or_share_property (quotations.test_property_contacts.PropertyInvitationApiTests)` |
| ERROR | `test_bulk_imports_selected_device_contacts (quotations.tests.CustomerApiTests)` |
| ERROR | `test_existing_exterior_calculation_can_use_shared_room_form (quotations.tests.PropertyApiTests)` |
| FAIL | `test_existing_other_role_is_rejected_without_creating_customer (accounts.tests.CustomerSelfRegistrationTests)` |
| FAIL | `test_property_invitation_signup_creates_account_contact_and_audit (accounts.tests.CustomerSelfRegistrationTests)` |
| FAIL | `test_activation_token_is_opaque_one_use_and_regeneratable (quotations.test_customer_share_links.CustomerShareLinkTests)` |
| FAIL | `test_tenant_can_view_property_quotation_but_cannot_approve_it (quotations.test_property_contacts.PropertyInvitationApiTests)` |
| FAIL | `test_save_and_edit_existing_pending_contact_preserves_request_state (quotations.test_saved_contacts.SavedContactAndCustomerConnectTests)` |
| FAIL | `test_bulk_imports_csv_and_skips_duplicate_mobile (quotations.tests.CustomerApiTests)` |
| FAIL | `test_messages_hide_unused_customers_and_open_selected_contact (quotations.tests.CustomerApiTests)` |
| FAIL | `test_area_supports_generic_surfaces_and_surface_group_deductions (quotations.tests.PropertyApiTests)` |
| FAIL | `test_ceiling_deduction_reduces_ceiling_without_reducing_walls (quotations.tests.PropertyApiTests)` |
| FAIL | `test_complete_room_measurement_is_saved_together (quotations.tests.PropertyApiTests)` |
| FAIL | `test_customer_can_select_and_download_each_measurement_record (quotations.tests.PropertyApiTests)` |
| FAIL | `test_exterior_room_save_replaces_only_selected_location (quotations.tests.PropertyApiTests)` |
| FAIL | `test_locked_room_calculation_cannot_be_deleted (quotations.tests.PropertyApiTests)` |
| FAIL | `test_multiple_custom_areas_can_be_saved_without_wall_or_ceiling (quotations.tests.PropertyApiTests)` |
| FAIL | `test_new_measurement_creates_no_record_until_first_valid_save (quotations.tests.PropertyApiTests)` |
| FAIL | `test_property_create_update_and_delete (quotations.tests.PropertyApiTests)` |
| FAIL | `test_property_supports_independent_measurement_records (quotations.tests.PropertyApiTests)` |
| FAIL | `test_room_calculation_can_be_reassigned_and_deleted (quotations.tests.PropertyApiTests)` |
| FAIL | `test_room_can_be_saved_with_ceiling_only (quotations.tests.PropertyApiTests)` |
| FAIL | `test_room_crud_calculates_area (quotations.tests.PropertyApiTests)` |
| FAIL | `test_room_window_can_be_saved_without_wall_or_ceiling (quotations.tests.PropertyApiTests)` |
| FAIL | `test_saved_room_measurement_can_be_edited_and_replaced (quotations.tests.PropertyApiTests)` |
| FAIL | `test_unchecked_ceiling_adjustment_adds_to_ceiling (quotations.tests.PropertyApiTests)` |
| FAIL | `test_wall_ceiling_and_custom_lines_can_be_deleted_individually (quotations.tests.PropertyApiTests)` |
| FAIL | `test_painter_can_message_contractor_before_applying (jobs.tests.JobAssignmentChangeTests)` |
