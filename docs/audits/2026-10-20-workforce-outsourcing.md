# Workforce and subcontract publishing audit — 20 October 2026

Scope: jobs, marketplace applications/bookings, project assignment, employee attendance/OT/wages and subcontract workflow backend; corresponding React handoffs. Read-only inspection initially, followed by root-authorized narrow fixes below. No business database changes, external messages or deployment. Existing dirty work preserved. Database verification belongs to the root audit runner; this report does not claim unrun tests passed.

## Workflow inventory and earlier claims

| Flow | Actual implementation and evidence | Assessment |
| --- | --- | --- |
| Contractor posts job → painter applies → contractor accepts/rejects | `backend/jobs/views.py:3113`, `:3370`, `:3610`, `:3777`; role and ownership checks, application locking | Implemented; existing workforce tests cover basic hiring. |
| Accepted application/confirmed booking → project | `backend/jobs/views.py:778` validates owned confirmed schedule, dates within hire, links source uniquely; `frontend/src/pages/Jobs.jsx:632`, `ApplicatorBookings.jsx:391`, `components/AssignHiringOutcomeDialog.jsx:36` expose the handoff | B1 handoff exists. Its downstream painter eligibility blocker was fixed in this audit. |
| Employee → assignment → response → on-the-way → start → completion | `backend/jobs/views.py:676`, `:2546`; contractor progress `:1019`; customer is notified and reads schedule | Implemented with advance and response gates. Actual attendance is a distinct record, not implied by assignment. |
| Painter cancellation request → contractor approve/reject; mutual transfer | `backend/jobs/views.py:3862`, `:3943`, `:3992`; `frontend/src/pages/JobActivity.jsx:66`, `:121`, `:149` | Implemented for marketplace records; reverse link cleanup remains a gap below. |
| Employee creation/activation/profile/history/deactivation | `backend/jobs/views.py:1293`, `:1433`, `:1698`, `:1221`, `:1496`; dedicated employee test suites | Implemented. No exhaustive activation/browser rerun performed by this audit worker. |
| Attendance → review → base/OT earnings → corrections | `backend/jobs/views.py:1867`, `:2007`; membership and attendance locks, version checks, earning adjustment history; `backend/jobs/overtime.py:25` rate history | Implemented; worker self-entry is today's PRESENT, contractor reviews, independent OT rates/postings are present. |
| Daily absence/10:30 alert (B2) | `frontend/src/pages/WorkSchedules.jsx:655` tests roster `painters.length`; `ContractorDashboard.jsx:61` agenda renders tasks/visits; `backend/quotations/workflow_dashboard.py` contains no attendance queue | Missing actual-attendance attention. Assigned staff counts cannot establish check-in. Recommend a read-only dated queue using attendance records, distinguishing missing, pending, absent and approved present; define cutoff/timezone before implementation. |
| Subcontract send → receive → employee response → progress → submit/correct/resubmit/approve | `backend/outsourcing/workflow.py:103`, `:125`, `:287`; `views.py:305`, `:405`; `frontend/src/pages/SubcontractWorkOrderDetail.jsx:79` | Implemented; completion gates employee state and optional per-scope quantities, with aggregate accepted quantity bounds. This is work-order completion/review; no separate milestone acceptance model was identified. |
| Subcontract attention (D1) | `backend/outsourcing/dashboard.py:5` filters owned submitted reviews and pending extra work, bounded deterministic previews; `docs/workflow-connections-2026-10-19.md:11` describes existing handoff | Implemented, not missing. Pending extras remain visible on closed orders by explicit existing policy. |
| Subcontract quote/invoice/payment/wage separation | `backend/outsourcing/views.py:542`, `:599`, `:634`, `:497`; `workflow.py:332`, `:510` | Main contractor invoice/payment and receiving-employer wage authority are distinct; invoice create and payment balance paths lock rows. |

## Confirmed defects fixed in this audit

1. **High — unrelated authenticated caller can mutate expired bookings.** Before the fix, guessed booking ID → PATCH action → expiry branch in `backend/jobs/views.py:2936` saved CLOSED before checking contractor/applicator identity. A third party could close another account's pending/confirmed expired booking. The handler now checks participant IDs before any expiry mutation. Valid participants retain automatic expiry behavior. Regression: `jobs.test_audit_booking_actions.BookingActionAuditTests.test_unrelated_contractor_cannot_expire_another_booking`.

2. **Medium — booking acceptance ignores running project conflict.** Pending booking → painter ACCEPT → conflict query checked only CONFIRMED schedule, although create/query helpers check CONFIRMED and IN_PROGRESS. A schedule started after booking creation could overlap the accepted booking. Acceptance now includes IN_PROGRESS. Regression: `BookingActionAuditTests.test_accept_rejects_overlapping_running_schedule`.

3. **Medium — additional-work decisions accept invalid states/money and stale overwrites.** Main contractor POST controls decision and approved_amount (`backend/outsourcing/views.py:689`). Raw Decimal conversion could raise on malformed input, negative amounts saved, and the service (`workflow.py:485`) accepted any status without validating choices; an arbitrary value hides the pending request and prevents further decisions. Two stale decisions could both succeed because atomic did not lock/reload. Service now locks/reloads, permits only APPROVED/DECLINED, validates finite nonnegative money at schema precision/range, and retains estimate default and zero approval. Invalid requests produce 400 before decision/event writes. Regression label: `outsourcing.test_audit_additional_work.AdditionalWorkDecisionAuditTests`.

4. **High workflow blocker — accepted marketplace hire cannot accept/start linked project.** Hiring assignment deliberately does not create employee membership (`backend/jobs/test_cross_module_hiring_assignment.py:63`). Painter ACCEPT/START only allowed employee membership or confirmed booking, denying a valid accepted job applicant. Both branches now share an eligibility check for a currently ACCEPTED source application owned by the assigned painter and schedule contractor, with current job dates covering the full schedule and job not cancelled/completed. Employee/booking branches remain available. Regression label: `jobs.test_audit_hiring_progress.HiringApplicationProgressAuditTests`.

5. **High financial integrity — advance REQUEST can erase confirmed receipt and advances can overcollect.** `WorkSchedulePaymentView` previously let contractor REQUEST overwrite CONFIRMED/PENDING_CONFIRMATION advance amount, reference, date and status, thereby removing the confirmed advance from revenue calculations. REQUEST/RECORD also compared only with quotation total, allowing another 80 against a 100 quotation already carrying 60 in ProjectReceipts; nonfinite Decimal values could raise or reach persistence. REQUEST now permits only unpaid states, validates finite positive schema-sized money, and REQUEST/RECORD respect remaining balance after project receipts. SUBMIT/CONFIRM recheck balance because receipts may arrive after the request. Quotation then schedule locking serializes with `backend/billing/views.py` project receipt creation, which locks the quotation. Existing unpaid requests remain revisable; existing one-advance state/retry behavior remains. Regression label: `jobs.test_audit_schedule_payments.SchedulePaymentAuditTests`.

## Confirmed remaining gaps / risks

**Medium — cancellation does not reconcile linked project roster.** `JobApplicationCancellationView` changes application status and cancels pending transfers (`backend/jobs/views.py:3862`); `complete_job_transfer` cancels the source and creates/reuses target (`:218`); booking CANCEL changes only booking (`ApplicatorBookingActionView`, around `:2985`). None updates `WorkSchedulePainter.source_application/source_booking` (`backend/jobs/models.py:193`). Reproduce: link accepted hire to confirmed schedule; cancel source; linked ASSIGNED/ACCEPTED roster entry remains. The B1 eligibility fix prevents that cancelled source alone from authorizing new work, but schedule completion still requires every non-released assignment to complete, so a stale record can obstruct progress. Transfers can also be rejected by the source-linked project's own conflict in `applicator_has_date_conflict` (`views.py:132`). Minimal policy: transactionally release source-linked not-started assignments on valid cancellation/transfer and notify relevant party; explicitly reject or route already-started work through a separate termination decision, preserving completion/attendance history. Do not silently release running site work. Not changed because lifecycle policy must be settled consistently.

**Medium — booking acceptance race remains unverified dynamically.** `ApplicatorBookingActionView.patch` has no transaction, worker lock or booking row lock. Parallel overlapping pending ACCEPT requests can each read no confirmed conflict and both save CONFIRMED. The schedule IN_PROGRESS fix addresses sequential correctness only. Use shared painter row serialization across booking/manual-assignment/hiring acceptance and prove with two database connections. No concurrent booking regression run in this worker, so this is a code-confirmed missing serialization path with dynamic reproduction outstanding.

**Medium — quote decisions lacked stale-state serialization; now fixed.** `backend/outsourcing/workflow.py:455` previously decorated `decide_quote` atomic but used caller-loaded quote/work-order state with no lock/refresh. Competing approve/reject could both pass SENT checks. The service now locks parent work order first, then quote and refreshes current status before ownership/decision checks. Two stale-object regressions preserve the first committed decision, agreed amount and event count. Dynamic concurrent reproduction is still outstanding.

**Missing feature — B2 absence alert and separate milestones.** Existing employee attendance and work-order completion are substantial implemented flows. Neither proves a timed no-check-in escalation or independently approved progress milestone exists. Keep these as explicit product work, not claims that attendance/review are altogether absent.

## Privacy and ownership checks reviewed

- Hiring assignment scopes accepted source and target schedule to contractor (`jobs/views.py:790`, `:825`); painter progress scopes assignment to request user.
- Employee history/detail and attendance bind membership to contractor/painter; assignment schedule contractor must match membership (`jobs/views.py:1931`). Attendance approval locks membership and row (`:2016`).
- Outsourcing work-order access uses `authority_for` and hides priced recipient drafts (`outsourcing/views.py:46`); employee operational assignment response lists only assigned painter and exposes scope/site operations, not financial pricing (`:367`).
- Recipient representation removes `private_pricing` and protects unaccepted legacy agreed amounts (`outsourcing/serializers.py:464`). Wage ledger is receiving employer only (`workflow.py:510`).
- No scanner claims are made; findings trace concrete HTTP input through authorization/state writes. Broader secret/dependency scans are owned by root audit.

## Verification inventory

New focused labels (root runner must record results):

- `outsourcing.test_audit_additional_work.AdditionalWorkDecisionAuditTests` — 5 tests including invalid/nonfinite/negative/range/precision money, state choices, default/zero, stale decision and receiver denial.
- `jobs.test_audit_booking_actions.BookingActionAuditTests` — 3 tests including third-party expiry, running conflict and valid/nonoverlapping behavior.
- `jobs.test_audit_hiring_progress.HiringApplicationProgressAuditTests` — 5 tests including end-to-end accept/start/complete and source identity/status/date rejection.
- `jobs.test_audit_schedule_payments.SchedulePaymentAuditTests` — 5 tests including confirmed/submitted immutability, invalid money, remaining balance, confirmation after another receipt and unpaid request revision.
- `outsourcing.test_audit_quote_decisions.QuoteDecisionAuditTests` — 2 stale acceptance/rejection tests.

Existing relevant evidence inventory, not newly claimed passing:

- `backend/jobs/test_cross_module_hiring_assignment.py:63` source link/no employment; `:94` foreign ownership; `:99` overlap; `:105` date envelope.
- `backend/jobs/test_audit_hiring.py:38` running overlap; `:102` reschedule confirmation conflict; `:122` competing confirmation; `:147` cross-path worker serialization; `:186` flexible worker race.
- `backend/jobs/test_audit_attendance.py:30` ambiguous legacy earning; `:43` bulk rollback; `:77` stale versions; `:104` concurrent correction; `:136` concurrent approval.
- `backend/jobs/test_employee_overtime.py:59` hourly setting/snapshot; `:91` separate OT retry; `:113` corrections/rejection; `:131` effective history.
- `backend/outsourcing/test_audit_finance.py:138` stale balance; `:193` stale transition; `:202` stale correction; `:236` same-key race; `:266` overpayment race; `:292` invoice race.
- `backend/outsourcing/test_dashboard_attention.py:57` main contractor ownership; `:90` current review state; pending closed-order extras are expressly tested.

Syntax verification passed for all seven edited/new Python files using `backend/venv/Scripts/python.exe -m py_compile`. No database test was run by this worker while the shared root PostgreSQL suite was active; the root runner owns all database test results.

The root baseline run surfaced a separate test API drift: `test_audit_attendance.py:106` unpacked two values from `sync_attendance_earning`, whose current base/OT contract returns four. The fixture now unpacks four while preserving all concurrent correction assertions. This failure occurs before concurrent requests and is not evidence of a database race. The modified attendance test, quote workflow and new quote test module also passed syntax verification. Source edits frozen for root verification.
