# Contractor catalogues and brochures — implementation

Implemented on 23 October 2026. Runtime verification remains deferred at the user's request.

## Entry points

- Services & Rates → **Catalogues & Brochures** (`/master-services?tab=catalogues`).
- Contractor customer conversations → Message tools → **Choose from catalogues**.

The existing services workspace remains available in its own tab. Library management is contractor-only.

## Library and sharing

- Upload a PDF, JPG, PNG or WebP of up to 10 MiB. Only file and title are required; a filename supplies the initial title.
- Optional category, brand/vendor, description, document type and service/product links are under More details. Category defaults to Other and type to Product catalogue; Our work and Brochure are also available.
- Search and category/type filters, active/archived views, desktop rows and mobile card styles, preview, edit, replacement, download, archive and restore are implemented.
- Share one to five current files to one eligible saved customer, with an optional message. Mixed composer uploads and catalogue choices share the existing five-attachment limit.
- Exact retries use a stable send key plus a server-side payload fingerprint and uniqueness constraint. A changed payload cannot reuse an accepted key.
- Device file sharing is attempted when supported. Otherwise the file downloads with instructions to attach it manually in WhatsApp. This does not measure delivery in WhatsApp.
- Messenger acknowledgement, blocked conversations and customer restrictions remain in force. Catalogue sharing does not add a connection-acceptance step.
- Library and share drafts use the shared Yes/No discard popup and preserve inputs after a failed request. Closing selection controls does not delete files.

## File identity and access

`ContractorCatalogue` contains contractor-owned metadata and a current-version pointer. `CatalogueVersion` contains an immutable private file and its validated metadata. A chat attachment can reference a version and records its own filename/title snapshot.

Replacing a file creates another version. Future library selections use the current version; previously sent messages keep their original bytes and filename. Archive hides an entry from future library selection without removing sent attachments. Existing, explicit message forwarding preserves the forwarded snapshot and existing source/destination conversation permissions.

Private originals default to `backend/private_catalogues/`, outside publicly served `MEDIA_ROOT`. `PRIVATE_CATALOGUE_ROOT` can configure another durable private directory; it must remain outside the public media directory. Include that private directory in deployment storage and backup planning. It is ignored by Git and provides no public storage URL.

Both library and message file requests require authentication. Library requests are owner-scoped; message streams authorize access through the conversation containing that attachment. Version streams use `private, no-store` and `nosniff` response headers. File extension, declared type and parsed PDF/image content are validated. Failed database writes and interrupted private file writes remove newly uploaded files.

## Additive interfaces

Existing chat routes and response keys are retained.

| Route | Purpose |
|---|---|
| `GET/POST /quotations/catalogues/` | Private list and upload |
| `GET/PATCH /quotations/catalogues/{id}/` | Metadata, archive and restore |
| `POST /quotations/catalogues/{id}/versions/` | Replace using `expected_version` |
| `GET /quotations/catalogues/{id}/versions/{version_id}/file/` | Owner-only authenticated file |

Chat message creation accepts optional `catalogue_version_ids` and `catalogue_send_key`. Current version and archive status are checked under catalogue row locks; retries are serialized on the conversation and retain a database uniqueness constraint.

## Local implementation operations

- SQLite backup created with the SQLite backup API: `.runtime-logs/before-catalogues-20261023-202459.sqlite3`.
- Applied additive migration `0133_private_catalogue_library` successfully using `migrate quotations 0133 --noinput --skip-checks`. No historical records were rewritten.
- Started the frontend on port 5173 and backend on port 8000. Backend uses `--noreload --skip-checks`.
- Source reviews covered API/UI contracts, file storage and ownership, immutable snapshots, exact retries, customer restrictions, account changes, focus restoration and stylesheet scoping. Review findings were addressed in source.

## Verification still pending

No tests, lint, build, type/parser checks, HTTP workflow checks or browser walkthroughs were run in this batch. Migration application and server startup are implementation operations, not workflow validation. Added `backend/quotations/test_catalogue_library.py` as unrun regression sources for the combined verification round.

The combined round should cover:

- Valid and invalid uploads, empty/oversized/mismatched/truncated/encrypted files, interrupted writes and database rollback cleanup.
- Contractor, customer, painter and employee permissions; two contractors; changed catalogue/version/attachment/conversation IDs; unrelated master links and recipients.
- Archive/restore, stale replacement selections, immutable files/title snapshots, original-message deletion, explicit forwarding and protected downloads.
- Both sharing entry points, mixed attachment limits, double-clicks, response loss/exact retries and concurrent sends/replacements.
- Account and conversation switching while requests are pending; safety acknowledgement; blocked/disabled/disconnected recipients.
- Yes/No/Escape, navigation cancellation, keyboard focus, native PDF/image preview, manual sharing and download fallback.
- Desktop/mobile layouts at 360, 390, 768 and 1440px.

No public catalogue links, automatic WhatsApp integration, bulk campaigns, delivery tracking, rate changes or PDF price extraction were introduced.
