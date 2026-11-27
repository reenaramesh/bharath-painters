# Truecaller share contact update

Implemented the approved review-before-save flow using the latest local files. Existing uncommitted edits were retained. No commit, push or deployment was performed.

## Behavior

The PWA accepts multipart POST shares at `/share-target` and redirects to `/share-contact` with caller data in the fragment, keeping it out of HTTP URLs and referrers. Name and mobile are editable; category starts unselected and contains exactly Painter and Customer. Remarks are optional and last. Only explicit Save creates a contact. Failed requests retain the form and its category, including after reload in the same tab. Guest users can sign in and resume; noncontractor users cannot save.

The existing CRM endpoint accepts JSON `contact_only: true` for this flow. It uses CustomerSerializer validation and SavedCustomerContact storage without account activation, OTP, customer connection approval, chat creation or property sharing. Globally existing customer identities are reused with contractor-private entered details. Scoped duplicates open the existing CRM detail page without overwriting it. Pending approvals remain pending.

Painter imports use a contractor-owned PainterContact because the inspected database has no painter address-book/invitation model and PainterProfile requires a user account. The additive model optionally references PainterProfile and never creates accounts, verification or employment. Per the user's later refinement, contacts now appear in a separate **Painters** module at `/painter-contacts`, with existing detail URLs at `/painters/contacts/:id`. Only owned painter contacts define duplicates; a global profile alone can be referenced on first save. Imported contacts remain unverified and private to their owner. The existing employee and public verified-professional directories remain separate.

Call Inbox records, actions and approval logic are unchanged. No unrelated workflow changes were made.

## Changed files

Backend:

- `backend/accounts/models.py`: contractor-owned PainterContact.
- `backend/accounts/migrations/0038_painter_contact.py`: additive table and owner/mobile uniqueness.
- `backend/accounts/painter_contacts.py`: scoped list/detail/create, E.164 validation and existing-profile resolution.
- `backend/accounts/urls.py`: painter contact routes.
- `backend/call_inbox/shared_contacts.py`: contractor/category-scoped duplicate lookup.
- `backend/call_inbox/urls.py`: lookup route only; existing event routes retained.
- `backend/quotations/shared_contacts.py`: contact-only CRM creation and duplicate handling.
- `backend/quotations/views.py`: explicit opt-in branch in the existing customer creation API.
- `backend/call_inbox/test_share_contacts.py`: focused API tests.

Frontend:

- `frontend/public/manifest.webmanifest`: multipart POST share target.
- `frontend/public/sw.js`: share POST interception before GET/dev guards; shell cache version update.
- `frontend/src/App.jsx`: review and painter contact detail routes.
- `frontend/src/pages/ShareContact.jsx`: review form, lookup, explicit save, errors and draft retention.
- `frontend/src/pages/share-contact.css`: scoped responsive form styles.
- `frontend/src/pages/PainterContactDetail.jsx`: owned contact details and call link.
- `frontend/src/pages/Painters.jsx`: retained the existing professional directory and removed the imported-contact block after moving it to its own module.
- `frontend/src/pages/PainterContacts.jsx`, `frontend/src/pages/painter-contacts.css`: independent contractor painter list, search, pagination, manual Add Painter, error recovery and duplicate links. The previous saved-contact block was removed from `Painters.jsx`.
- `frontend/src/config/navigation.js`: contractor-only Painters entry with active-detail alias.
- `frontend/src/utils/navigation.js`: direct contact detail fallback to the new module.
- `frontend/src/components/ContractorProfileDetails.jsx`: shared Call/WhatsApp helper preserves explicit international country codes while retaining default India handling for national numbers.
- `frontend/src/utils/painterModule.test.mjs`: module navigation and role tests.
- `frontend/src/utils/sharedContact.js`: shared text extraction.
- `frontend/src/utils/sharedContact.test.mjs`, `frontend/src/utils/shareTarget.test.mjs`: parser and service worker tests.

QA/documentation:

- `qa/share_contact_check.py`: repeatable Playwright browser checks with mocked API responses.
- `qa/painter_module_check.py`, `qa/painter-module/*.png`: list/form/detail behavior and screenshots at 360/390/430/768/1440px, plus contractor-list reference screenshots.
- `qa/share-contact/review-{360,390,430,768,1440}.png`: reviewed screenshots.
- `docs/plans/2026-10-16-truecaller-share-contact.md`: implementation plan.
- `docs/plans/2026-10-16-painter-contact-module.md`: separate module refinement.
- This report.

## Validation and remaining limits

Frontend production build, targeted lint, five parser/service-worker tests, browser checks and migration consistency check passed. Browser checks cover explicit-save behavior, required category, category switching, existing-contact links, failed/offline requests, reload retention, malformed shares, keyboard focus, painter detail navigation, guest/noncontractor denial, real service-worker multipart navigation POST and overflow at all five captured widths. Browser API responses are mocked; Django tests exercise real database/API behavior separately.

Final Django regression: **30 tests passed** using `backend/venv/Scripts/python.exe backend/manage.py test call_inbox.test_share_contacts call_inbox.tests quotations.test_saved_contacts --noinput --keepdb`. This covers missing names, invalid numbers, duplicate painter/customer contacts, existing directory profiles, same number in both categories, pending approvals, account side effects, unauthorized users and contractor isolation. A query-combination error found during the final expansion was fixed and the entire targeted suite rerun successfully.

Static review found no remaining high or medium issues after the existing-profile and unreadable-payload fixes. `makemigrations --check --dry-run` reported no changes; its only warning concerned the existing development email backend. The build emitted plugin timing diagnostics but completed successfully. Targeted lint and whitespace checks passed.

On continuation, `accounts.0038_painter_contact` was applied successfully to the local SQLite database after creating `backend/.qa-temp/share-contact-before-0038.sqlite3`. All 109 pre-existing business tables were compared against the backup and their rows are unchanged. Django added only the expected migration row, content type and four model permission rows, plus the empty painter-contact table. Unrelated pending jobs and outsourcing migrations were left untouched. Django system checks passed with the existing development-email-backend warning.

Post-migration verification rerun: all 30 targeted Django tests passed in 73.484 seconds, all five parser/service-worker tests passed, and the complete Playwright share-contact check passed again at all five widths. No business contacts were inserted into the user's database during QA.

Physical Android installation and Truecaller share-sheet delivery were not available for testing; ADB is not available on PATH. The multipart POST path was exercised in Chromium, but an installed Android PWA still needs a device smoke test. Existing installations may need their manifest refreshed or a reinstall before showing the new share target. See the official [Chrome Web Share Target documentation](https://developer.chrome.com/docs/capabilities/web-apis/web-share-target).

Parsing covers text/title/URL shares. Provider payload variations may require manual correction in the review form; a missing name must be entered before saving. No contact is queued or saved automatically while offline. Full unrelated application suites and a screen-reader audit were not run.

## Android device smoke test still needed

1. Use an installed PWA build containing the updated manifest and service worker. In Truecaller, share a caller with name and number to Bharath Apps.
2. Confirm the review form opens, both fields are prefilled and editable, no category is preselected, and only Painter/Customer are offered. Confirm no contact appears before Save.
3. Save a new Painter and a new Customer separately. Confirm the appropriate detail screen opens and each entry appears only in the saving contractor's list. Confirm no login, verification, employment, OTP or property-sharing action occurs.
4. Share those numbers again. Confirm View Existing Contact replaces Save in the matching category; test a number present in both categories and switch categories.
5. Share a number without a name, correct an invalid number, disconnect the network before saving, and retry after reconnecting. Confirm entered details and category survive errors without duplicate records.
6. Repeat with an expired session and a noncontractor account. Confirm sign-in/resumption or access denial. Capture the actual Truecaller text payload if automatic extraction differs from the browser fixtures, excluding unrelated personal data.

## Separate module and contractor-layout refinement

The contractor sidebar now includes **People & Network → Painters**. Truecaller contacts selected as Painter save into this module using the existing API/model; no additional migration is required. Manual Add Painter uses Name, Mobile Number and optional Remarks. Contact detail links return to Painters. Customers and employee workflows are unchanged.

Per the latest request, both list and detail use the existing contractor-network presentation: the same compact table styling on desktop/mobile and shared Call/WhatsApp links. Desktop has Painter, Contact, Remarks/status and Actions columns; mobile retains three columns and places View contact in the status cell, matching the contractor list. Detail uses the contractor contact panel styling. No project/employee values are invented for imported contacts.

Validation for this refinement: 30 Django regressions passed (102.483s), including creating an owned unverified contact referencing an existing verified global profile without creating an account. Nine Node navigation/parser/service-worker tests and targeted lint passed. Playwright covers table column changes, search, add, validation retention, duplicate handling, detail/back navigation, unavailable-ID recovery, list retry and international Call/WhatsApp links. Screenshots were compared with the actual contractor-network screen at 390px and 1440px. The local production preview is rebuilt with `/api` targeting the local backend; no push or deployment.
