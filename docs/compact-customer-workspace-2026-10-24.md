# Compact customer directory and profile

Implementation batch: 24 October 2026. Execution and browser verification remain deferred at the user's request.

## Customer screens

`/customers` uses compact Customer, Properties, Contact status, Next follow-up and Actions columns, with equivalent cards below the available table width. Property name/count share one cell; portal status is compact. Call, WhatsApp and More actions are grouped. Search, property/name sorting, page sizes, pagination, imports and phone-first creation are retained. Historical connection filters are under More filters.

The next scheduled date is derived from one batched call to the existing pending-task endpoint per directory refresh. Only valid, dated, unfinished tasks participate. Failed task loading has an independent retry, and does not hide customer records.

Profiles, including `/customers/57`, use a compact wrapping identity block with separately labeled Contact status and Portal status. Add follow-up, Call and WhatsApp sit beside the identity on desktop. Edit, Email, Payment history and eligible activation actions are in More. Activation sharing continues through its dialog rather than expanding the header.

The five tabs are Overview, Leads, Properties, Quotations and Activity. They wrap on mobile, support arrow/Home/End keyboard navigation, and retain mounted panels during tab changes. Overview includes the next dated unfinished follow-up, record counts, requirements when present and expandable contact details. Empty requirement filler and generic Customer record text are removed. Leads show service/enquiry, progress, owner and next follow-up with eligible Update actions. Properties and quotations retain their creation/navigation links as compact rows.

Activity separates follow-ups and incoming calls, with independent resource states/retries and incremental history display. Follow-ups show recorded-by and outcome information even without notes; linked enquiries remain distinct from general customer activity. Mark done is limited to unfinished dated follow-ups. Undated notes remain activity records.

## Follow-up choice and retained drafts

Add follow-up opens a choice between General customer follow-up and the customer's eligible active enquiries. It never preselects an enquiry. Lead updates use the existing fresh-detail quick-update dialog, stable submission key, selected-task completion, date shortcuts and optional notes.

General follow-ups remain customer-level records with no opportunity ID. They reuse India-time shortcuts, including Tomorrow at 10:00 am, and require a note or reminder. Site visits still create the existing portal notification and prepare manual WhatsApp sharing. A failed save keeps the entries. An accepted save clears its draft before refreshing, so Retry refresh cannot submit it again.

General, per-lead and customer-edit drafts are retained during tab changes, refreshes and dialog dismissal for the current customer page visit. Shared Yes/No navigation protection warns before discarding them; reload/tab close keeps browser-controlled warnings. Account/customer resource keys and request generations ignore obsolete responses. Customer editing submits changed draft fields only, avoiding overwriting unrelated changes received during a focus refresh.

## Existing interfaces and privacy

No routes, model fields, migration or historical data changes were added. Existing customer, customer-filtered lead, follow-up, pending-task and incoming-call routes are reused.

The existing general follow-up POST now optionally honors its existing `creation_key` field: a same-content retry returns the original record, while a conflicting immutable payload returns 409. Requests without a key and existing lead-linked callers keep their prior creation flow. The keyed path locks the customer to serialize saves, enforces contractor ownership and current relationship/account restrictions, and does not repeat site-visit notifications on replay.

Task writes now recheck current contractor/customer permissions under transaction locks rather than depending on the UI's earlier GET. Blocks, disconnections and disabled customer accounts prevent completion. Lead-linked task writes lock the lead before its task to match existing lead-update ordering. Repeating an already-applied completion does not change its timestamp or duplicate its history event.

Customer detail serializers now expose the existing optional GST field, using the same contractor-specific projection as other contact fields. Existing keys, record IDs, document snapshots, quotation/financial rules and business ownership remain intact. Customer contact status is independent of individual lead outcomes.

## Source review and deferred checks

Source review covered controller/component contracts, resource scoping, stale requests, restricted actions, exact retries, accepted-save refresh handling, draft retention, navigation protection and transaction ordering. It identified and repaired unrelated-field overwrites from retained drafts and missing write-time permission checks on task completion.

Added unrun regression sources in `backend/quotations/test_customer_profile_followups.py` and `frontend/src/components/customers/customer-workflow.test.mjs`. These cover general reminder/note behavior, retry conflicts, notification deduplication, task completion, contractor isolation, restrictions, local GST projection and helper defaults.

No tests, lint, build, type/parser checks, HTTP workflow checks or browser walkthroughs were run. No claim of verified visual rendering or passing tests is made. Local development servers are started separately as runtime operations.

The combined round must cover customer 57, long/empty profiles, multiple enquiries, saved/restricted contacts, activation dialogs, lead/general selection, optional notes and reminders, valid completion actions, failed saves/refreshes, retained drafts, account switching and two-contractor isolation. Confirm customer/lead/task agreement, keyboard/dialog focus, existing property/quotation creation paths and layouts at 360, 390, 768 and 1440px. Broader backend workflow/permission regressions and frontend checks remain pending.
