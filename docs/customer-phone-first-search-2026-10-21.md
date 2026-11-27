# Phone-first customer search

Add customer now starts with a mobile-number search in both the customer directory and quotation builder. Existing contacts offer Open customer or Use this customer. Only a number absent from the requesting contractor's contacts reveals the name field and Save customer action.

## API and privacy

- `POST /api/quotations/customers/lookup-contact/` accepts `mobile` and requires an authenticated contractor.
- Responses contain `state` (`FOUND`, `NEW`, `UNAVAILABLE`) and `normalized_mobile`. Only `FOUND` includes a minimal `customer` (`id`, local `name`, local `mobile`, `connection_status`) and `can_use`.
- Lookup uses the identity's normalized phone, then checks this contractor's saved contact, connected relationship, or permitted legacy ownership. It never returns another contractor's contact details. Lookup creates no account, contact, connection, or invitation.
- Restricted saved contacts remain discoverable but cannot be selected for quotations. Disabled accounts, role conflicts and unsaved explicitly restricted relationships return `UNAVAILABLE` without contact details.
- The existing global `check-mobile` API remains unchanged.

## Saving and races

The form posts `only_if_new_contact: true` to the existing atomic customer-save endpoint. After locking the customer identity, the endpoint returns an already-saved contact with `already_saved: true` without modifying its fields, relationship or invitations. The form then displays the existing-contact result. Existing callers without the flag retain their previous save behavior.

Different contractors saving the same normalized number keep separate details and relationships under one customer identity. Database constraints continue to handle simultaneous creation. No schema or data migration is added by this change.

Changing the input clears the previous result and name; outdated responses are ignored. Search errors remain retryable. Name entry receives focus after a new-contact result. Existing popup dismissal protection is preserved.

## Verification

- `quotations.test_customer_contact_lookup`: normalization, local ownership, non-disclosure, restricted/disabled accounts, authentication, legacy API compatibility and guarded saves.
- `quotations.test_direct_customer_save`: simultaneous requests by the same contractor and two contractors, plus existing sharing and isolation coverage.
- `qa/direct_customer_save_check.py`: two contractors, one customer identity, private details, quotation sharing and customer portal visibility against the disposable API on port 8007.
- `qa/phone_first_customer_check.py`: existing-contact navigation, invalid input, retry, stale responses, a contact saved while the form is open, 390px mobile rendering and existing-customer selection in quotations.
- Frontend type checking, targeted lint, contract tests and production build.

Verified on 2026-10-21: the broader quotations, billing, accounts and call-inbox suite completed 578 tests successfully (6 skipped). All 8 frontend contract tests passed, along with type checking, targeted lint and the production build. Both native Playwright walkthroughs passed. A read-only request to the working local backend also confirmed the requested existing contact returns `FOUND` and can be used. Both development services remain running on ports 5173 and 8000.

Lead integrations remain deferred. Customer login and quotation acceptance behavior are unchanged.
