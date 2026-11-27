# Lead assignment and action list — 22 October 2026

## Implemented behaviour

- Contractor-created leads default to Myself. Creation and detail support selecting an active, verified in-house employee or leaving the lead unassigned. Only the owning contractor can assign/reassign. Employees receive an in-app assignment notification, and assignment changes enter the existing lead history.
- The contractor's list shows the owner and supports All team members, Myself, Unassigned and eligible employee filters. The employee's My leads navigation and lead screens show only their current assignments from active employment relationships. The issuing business's saved customer details are used even when another contractor shares the same customer identity.
- Employees can record contact method, outcome, conversation notes, next action/date and completion of a visible lead task. They cannot create/edit/reassign leads, prepare quotations or access contractor-only customer/property/financial screens through delegation. Private contractor notes and NOTE entries are withheld, as are financial amounts, property/work references and contractor-only action URLs. Work/quotation status remains visible.
- Quotation required notifies the contractor and moves pre-work enquiries into quotation preparation. Site visit required similarly marks the visit step. Follow-ups cannot manufacture quotation acceptance or work completion.
- The desktop lead list has a right-side action rail. At smaller widths it moves above the cards. Need to call, Need quotation, Follow up after quotation, Visits / area calculation, Work in progress and Payment pending use live lead counts. Sales categories are exclusive, quotation families avoid duplicate revision counts, and actual sent timestamps resolve quotation-required requests. Accepted work stays out of sales queues; completed unpaid work stays visible.
- Today/Overdue badges highlight urgency; action rows sort by urgency. Filters apply equally to list and summary. List, summary and employee options have their own loading/error/retry paths. Existing queue query values remain accepted; the default view is now All active so newly captured undated enquiries remain visible.

## Compatibility and access

Existing lead routes and response keys remain. Added contractor-only `GET /api/quotations/leads/assignees/`, `assigned_user` filtering (numeric ID or `unassigned`), assignee/business/capability response fields, action queue flags and summary `urgency` counts. Employee lead requests use a shared access policy; restricted responses retain legacy keys with private fields empty/null.

Migration `0132_lead_employee_followup_actors` adds nullable `performed_by` and `completed_by`, plus the additive Quotation required outcome. `created_by` remains the contractor ownership key used by existing customer/task views. Historical actors fall back to their original creator; no history, identities, payroll or financial totals are rewritten.

The migration was applied successfully to the local database after saving `.runtime-logs/before-lead-assignment-20261022-203709.sqlite3`. The development backend was restarted on port 8000; the frontend remains on 5173. No production deployment or git commit was made.

Employee follow-up writes lock the lead, active membership and customer/connection eligibility, and recheck the relationship before saving. Reassignment and team removal revoke subsequent access. Actor attribution uses the actual updater, preserving the original follow-up author. Scheduling's painter serialization locks use PostgreSQL FOR NO KEY UPDATE so scheduling still serializes competing roster writes while permitting follow-up actor foreign-key checks and avoiding a painter/lead lock cycle.

## Verification status

The subsequent [compact lead-detail presentation](lead-detail-cleanup-2026-10-22.md) replaces the always-visible forms/cards with Overview, Activity and Linked records tabs and persistent-draft dialogs. Its runtime and visual verification is also deferred.

**Tests, lint, type checks, builds and browser walkthroughs are deferred at the user's explicit request.** Backend and frontend source received static reviews; this is not runtime or visual verification. The new regression file is written but has not been executed. Local schema application and server restart are operational steps, not acceptance-test results.

Combined round:

- Run `quotations.test_lead_employee_assignment`, `quotations.test_lead_workspace`, customer-contact/permission regressions and existing customer/painter workflow regressions, followed by the project's frontend lint/type/build checks.
- Exercise two contractors sharing one customer phone, multiple employees, private notes, draft/quote/financial redaction, direct ID/parameter changes, disabled/conflicting accounts, explicit blocks and disconnected contacts.
- Verify creation default, assignment/reassignment, inactive/flexible/foreign employee rejection, employee follow-up ownership/actor/completion, duplicate submissions and contractor task/customer synchronisation.
- Verify lead counts and their filters through first call, quotation required, draft, sent/viewed, revised draft, resend, acceptance, scheduled/in-progress work, completed unpaid and settled history.
- On PostgreSQL, check concurrent follow-up versus reassignment, membership removal, customer restriction and schedule acceptance, with no deadlocks or post-revocation writes.
- Walk contractor and employee screens at 360, 390, 768 and 1440px; cover keyboard controls, owner changes, urgency labels, long names, empty queues, stale responses and independent retries.

Automatic allocation, new sales-staff accounts and external lead integrations remain deferred. Google Maps search-coordinate parsing is a separate pending plan and was not changed in this batch.
