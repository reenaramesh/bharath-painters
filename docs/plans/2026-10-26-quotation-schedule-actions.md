# Quotation work dates and schedule reference

Approved: contractor sets dates and starts work from quotation details; Work schedules shows the linked quotation in a read-only popup.

Design: compact field-work card using existing typography, white surface, blue accent, 12px radius and 8/16/24px spacing. Native date inputs, persistent inline errors, labelled loading state and keyboard focus. Keep WorkSchedule as the source of dates/status; no duplicate quotation date fields or schema change.

- [ ] Add regression tests for loading, schedule creation, date revision/reason, independent start, retained schedule after failed start, duplicate request blocking and PDF popup.
- [ ] Add isolated `QuotationScheduleCard.jsx` using the existing schedule list/create/progress endpoints. Do not create a second schedule; reuse linked ID. Surface API validation, terminal states and retry. Update quotation status from successful work actions.
- [ ] Replace old accepted-only navigation/banner with the contractor card in `QuotationDetail.jsx`.
- [ ] Add `ScheduleQuotationReference.jsx` using the authorized PDF endpoint and existing modal preview; local busy/error state and stale-request guard. Mount inside each schedule summary.
- [ ] Verify focused tests, lint/build, disposable backend contract tests and actual desktop/mobile browser workflows including PDF popup and keyboard close.

Existing worktree changes are preserved; no commit, deployment, real customer data changes or external messages. Date-save and start are explicit separate operations; a failed start preserves the saved schedule. Existing backend eligibility/version/conflict checks remain authoritative.
