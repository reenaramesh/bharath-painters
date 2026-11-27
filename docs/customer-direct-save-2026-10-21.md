# Customer saving and direct quotation sharing

Contractors now save a customer's phone number and their private contact details in one request. Normal saves establish the CRM relationship immediately, with `CONTACT_SAVE` provenance and a `CONTACT_SAVED` audit entry. No customer acceptance is recorded or required. Customer account activation and quotation accept/reject actions remain separate.

The global normalised phone constraint and permanent customer ID remain authoritative. Concurrent saves reuse the same identity. Saved details, searches, counts, dashboards, conversations, financial views and document identity are scoped to the issuing contractor. Historical quotation snapshots remain unchanged. Disabled accounts, explicit blocks, disconnections and rejection history are preserved.

## Database changes

- `0127_customer_contact_save_origin` adds relationship provenance and the audit action.
- `0128_connect_saved_customer_contacts` connects eligible pending saved contacts, retires their pending connection links and preserves original-owner contact details. It does not change customer IDs or quotations, and does not reconnect explicitly restricted relationships.
- Both migrations were applied locally after a SQLite backup at `backend/.runtime-logs/db-before-customer-direct-save-20261021.sqlite3`. Identity, quotation and restricted-relationship invariants were compared before and after migration.

## Verification

- Broad backend regression: 565 tests, 6 skips. Test-only settings use a disposable `test_bharath_audit_` SQLite database, MD5 password hashing and standard static-file storage; legacy-schema tests require that database prefix.
- Final focused backend regression after transaction locking and preservation changes: 90 tests, 1 skip. This includes file-backed SQLite concurrent saves, private details, cross-contractor access, PDF identity and migration behaviour.
- Frontend type check, targeted lint, production build and 8 contract tests passed.
- `qa/direct_customer_save_check.py` exercises two contractor browsers saving the same phone, immediately submitting separate quotations, mobile keyboard access, and customer quotation visibility. It uses isolated fixtures prepared by `backend/qa/prepare_direct_customer_save.py` and a separate backend on port 8007. Screenshots and results are in `output/direct-customer-save/`.

Website, Facebook and WhatsApp lead integrations are deferred. Existing explicit connection endpoints remain available for legacy clients; ordinary customer creation no longer uses that workflow.
