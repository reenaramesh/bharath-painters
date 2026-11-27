# Failed regression repair — 11 October 2026

The 32 failures identified in the pre-push audit have been repaired. This report supersedes the failure recommendation in `pre-push-three-role-workflow-audit-2026-10-11.md` for these cases. Final verification results are recorded below; historical audit logs remain baseline evidence.

## Production corrections

| Feature | Previous issue | Correction | Production file |
|---|---|---|---|
| Property sharing | Unauthorized sharing raised an undefined `PermissionDenied` exception. | Import the DRF exception; existing authorization now returns its intended denial. | `backend/quotations/views.py` |
| Customer signup | Rejecting an existing non-customer login left a newly created Customer identity. | Check existing login role/password eligibility before creating or retiring customer identities. Existing later checks remain. | `backend/accounts/views.py` |
| Painter public-job messaging | Available-work popup exposed Message, but an unassigned Painter received 403. | Verified, active freelance Painters may initiate contact with a verified, active contractor who has an OPEN/PARTIALLY_FILLED job. Existing work contacts still work. Replies are limited to the exact established participant pair. | `backend/quotations/views.py` |
| Measurement validation | Malformed room IDs could raise server exceptions and provision an empty measurement record. | Validate property access and bounded integer room reference before creating records. Preserve the existing exterior marker. Reject mismatched measurement versions with rollback. | `backend/quotations/views.py` |

A public hiring post does **not** let a contractor initiate arbitrary Painter conversations. Unverified and unconnected in-house Painters remain denied for public-job contact. No customer quotations, prices, tax calculations, saved records, database values or historical documents were modified by these corrections.

## Test repairs and new coverage

- `backend/quotations/tests.py`: connected-customer fixtures for property/measurement APIs; canonical normalized mobile lookups; soft-deleted message assertions that check hidden text; malformed, missing, boolean, fractional, Unicode and out-of-range room references.
- `backend/quotations/test_property_contacts.py`: use the existing nested invitation response; test view-without-approval through explicit custom permissions; separately verify an explicit quotation-approval grant without making the contact primary.
- `backend/accounts/tests.py`: invitation signup now verifies the current authorized-contact role, independent Tenant relationship and Site Coordination permissions.
- `backend/quotations/test_customer_share_links.py`: exercise the required email OTP before activation, with local test email delivery. Keep opaque tokens, regeneration and one-use checks.
- `backend/quotations/test_saved_contacts.py`: saving an already-existing pending contact is idempotent (200); pending state, notes and privacy checks remain.
- `backend/jobs/tests.py`: an available hiring post is present for pre-application contact; verify no application is implicitly created, the contractor can reply, and unrelated/no-job, unverified, in-house and arbitrary contractor-initiated contact remain denied.
- `backend/accounts/test_email_setup.py`: capture the newest inserted delivery log by primary key and verify status, provider and error code. The earlier timestamp-only `first()` assertion could select a same-timestamp success log. Secret/OTP redaction assertions remain.

No tests were removed or skipped to clear failures. One existing PostgreSQL-only concurrency test remains skipped under SQLite.

## Verification

| Check | Result |
|---|---|
| Original failed cases | **32 passed**, zero failures/errors. |
| Broad backend suite after repairs | **451 executed: 450 passed, 1 skipped**, zero failures/errors in the first complete repaired run. |
| Final backend repeat after additional room-ID validation | **451 executed: 450 passed, 1 skipped**, zero failures/errors; 193.763s, runner exit 0. |
| Authentication with normal password hashing | **15 passed**, clean runner exit 0. |
| All frontend tests | **100 passed**, zero failures. |
| Fresh Contractor / Customer / Painter route audit | **76 routes passed**: 39 / 19 / 18, no unexpected API failures or document overflow at 360/1440px. |
| Painter public job Message → confirmed send → Contractor reply | **Passed**; both sends returned 201, actual persisted message verified, no job application created. Five Painter screenshots at 360/390/430/768/1440px and Contractor reply at 390px. |
| Whitespace validation | Passed for edited tracked code. |

Broad backend tests use an in-memory SQLite database, temporary media and a fast password hasher **only inside the test process**. Normal application password configuration and permissions are unchanged; authentication was also tested with normal hashing. Normal migrations were executed against the isolated test database. No saved/production database migration or deployment was performed.

Evidence:

- `docs/previews/pre-push-backend-failed-verified.log`
- `docs/previews/pre-push-backend-full-verified.log`
- `docs/previews/pre-push-backend-auth-verified.log`
- `docs/previews/failed-test-repair-frontend.log`
- `docs/previews/failed-test-repair-role-audit/browser-results.json`
- `docs/previews/failed-test-repair/browser-results.json` and screenshots.

Browser harness adjustments followed actual controls: View details opens the job card; its shell does not expose an ARIA dialog role; the first-send safety confirmation must be accepted before expecting persisted messages. Early failed attempts were harness/navigation issues; only the final persisted-send/reply run is reported as passing. Navigation timeout was raised to 60 seconds in QA while the local test workload was high. No production UI code changed.

## Checkpoint and additional QA files

Checkpoint before changes: `refs/checkpoints/failed-regressions-2026-10-11`, commit `00d0e64aca0e3855ef69533674a9becd6610c2d4`. Ordinary Git staging and unrelated existing changes were preserved.

QA changes: `backend/qa/pre_push_backend_verification.py` adds the original-failure subset mode; `backend/qa/pre_push_role_verification.py` adjusts QA navigation timeout; new `backend/qa/failed_test_repair_verification.py` verifies the actual job-contact browser flow. This report and the listed artifacts are separate from production application changes.

## Remaining limits

PostgreSQL concurrency is not verified in this SQLite environment. Real email/WhatsApp/SMS delivery, camera hardware and every possible downstream business action are not claimed as tested. No automatic push or deployment occurred. Frontend production files were unchanged in this repair; the build/lint results from the preceding audit remain prior evidence rather than newly executed checks.
