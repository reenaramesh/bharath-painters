# Shared Yes / No confirmation popups — 22 October 2026

## Implemented behaviour

Delete, remove and discard actions use one shared asynchronous app dialog. Its question names the action; optional detail identifies the affected record. No is secondary and receives initial focus, Yes confirms, Escape declines, and clicking outside does not confirm. The dialog uses the existing purple app theme, typography, touch controls and focus management. Native modal inertness is released before an awaiting handler resumes, and confirmation events do not bubble into underlying editors.

Only one request can be pending. Additional requests are declined rather than queued. Stale answer IDs, route/auth changes, cancellation and host disposal cannot approve an old request. No mutations occur through the service itself; existing handlers still own their existing API requests, error messages, loading state and success refresh.

Property removal now asks **Are you sure you want to remove this property?** Its existing board-removal semantics are unchanged. Saved quotation drafts and recovered local drafts use distinct questions and retain their different existing deletion/reset operations.

## Coverage and preservation

- Contractor/customer/painter/admin pages: property and Area Calculation removal, room/surface/opening deletion, quotation drafts, payment-entry deletion, work photos, messages, availability blocks, portfolio projects, employee removal, service catalogue/package removal, customer relationship removal, account access/mobile release and account deletion.
- Components and editors: work-order/project-scope/assignment removal, vendor and quotation-source resets, entered draft rows, profile images/documents/social links, offline queued changes, recovered local drafts and explicit unsaved-change discards.
- Quotation builders: item/special-wall deletion, awaited child deletion callbacks, customer/property/type/measurement changes that would clear draft selections, and clear-selections actions. Controlled fields keep their previous value while asking. No preserves the selected editor and entered values.
- The audit includes legacy work-offer preparation/quotation resets, project changes in Work Changes, pending property access removal, subcontractor quote-panel drafts, contractor settings and the measurement trial editor. Blank untouched row cleanup and ordinary filters/selections do not gain prompts.
- Retained lead forms and item editors opt out of generic discard protection because closing them keeps parent-backed drafts. A separate local new-room name is protected before its editor unmounts, and deletion/dismissal is blocked while its room request is saving.

Sending quotations, customer quotation decisions, payment-received confirmations and other non-destructive/security confirmations retain their existing UI. Existing required reasons and backend permissions/restrictions remain. Automatic cleanup after successful saves and logout remains immediate. No browser confirm API is overridden. No backend routes, database fields, deletion semantics or financial calculations were changed.

## Shared interfaces and navigation

`confirmAction({ question, detail?, owner? })` returns a boolean promise. The provider registers a host and settles only the current request; owner-specific cancellation is available to guards. Shared dialogs gained optional protection, initial-focus, native-ref and event-isolation props; existing callers keep their default behaviour.

`popupInputProtection.js` blocks the original dirty dismissal synchronously, asks asynchronously and replays the intended close/cancel once after Yes. Handled/readonly roots prevent duplicate prompts. No keeps data and the form open; removed roots or disposed protection cannot replay a stale dismissal.

`draftNavigation.js` confirms dirty in-app push/replace/go navigation. Known-index Back/Forward attempts restore the source entry before opening the question, then replay the chosen target only after Yes. A shared coordinator and replay permission avoid duplicate prompts from nested guards. Native beforeunload warnings remain browser-controlled. History entries without router indexes retain the prior pass-through behaviour because a reliable restoration delta is unavailable; no artificial history entries are added.

## Verification explicitly deferred

**No tests, lint, type checks, parser checks, builds or browser walkthroughs were run**, as requested. Source-only implementation and integration reviews were completed, and their concrete findings were repaired. These reviews do not establish runtime, visual or accessibility conformance.

Existing asynchronous draft-navigation and grouped-quotation fixtures were updated, and focused confirmation-service test source was added; all remain unexecuted for the combined round.

The combined round must cover:

- Yes/No/Escape/outside behaviour, initial No focus, keyboard traversal, focus return and readable layouts at 360, 390, 768 and 1440px.
- Duplicate clicks and stale answers; route/auth changes; unmounting; nested popup guards and confirmation event isolation.
- Each covered delete/remove/discard action, API failures and retries, and distinct local versus saved drafts.
- Retained lead/item drafts versus local new-room/quote-form drafts; No must preserve values and selection. Pending room saves must block item deletion.
- Indexed Back/Forward restoration and replay, nested guards and cleanup, native reload/tab-close warnings, and the documented unindexed-history limitation.
- Required reasons, existing role restrictions, contractor isolation and unchanged sending/approval/payment-received flows.
