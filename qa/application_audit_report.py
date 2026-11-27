"""Rebuild the single audit report from retained local evidence; no database access."""
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "output/application-audit"
inventory = json.loads((OUT / "inventory.json").read_text(encoding="utf-8"))
current_sqlite_path = OUT / "sqlite-current-audit-final.json"
if not current_sqlite_path.exists():
    current_sqlite_path = OUT / "sqlite-current-audit.json"
current_sqlite = json.loads(current_sqlite_path.read_text(encoding="utf-8")) if current_sqlite_path.exists() else None
local_schema_ready = bool(current_sqlite and not current_sqlite["database_audit"]["schema_gaps"]
                          and not current_sqlite["database_audit"]["migration_gaps"])
local_activation = "Local schema PRESENT (observed); target NOT VERIFIED" if local_schema_ready else "NO"


def cell(value):
    if isinstance(value, list):
        return "<br>".join(cell(item) for item in value) or "—"
    return str(value).replace("|", "\\|").replace("\n", " ").replace("<int:", "&lt;int:").replace("<str:", "&lt;str:")


def artifact(name):
    return f"[{name}](../output/application-audit/{name})"


def result(name):
    path = OUT / name
    if not path.exists():
        return "PENDING"
    raw = path.read_bytes()
    source = raw.decode("utf-16" if raw.startswith((b"\xff\xfe", b"\xfe\xff")) else "utf-8", errors="replace").replace("\r\n", "\n")
    if name in {"property-59-readonly-browser.json", "property-59-saved-browser.json", "property-59-unavailable-browser.json"}:
        proof = json.loads(source)
        subject = "read-only snapshot" if proof.get("snapshot") else "database"
        return proof.get("result", "NOT VERIFIED") + (f"; {subject} unchanged" if proof.get("unchanged") else "; CHECK DATABASE HASH")
    if name == "sqlite-api-copy-check.json":
        proof = json.loads(source)
        return f"{len(proof['checks'])} GET checks; {sum(row['status'] >= 500 for row in proof['checks'])} server errors; disposable copy only"
    if name in {"sqlite-browser/results.json", "sqlite-browser/focused/results.json", "sqlite-browser/locked-green/results.json", "sqlite-browser/locked-red/results.json", "sqlite-browser/employee-sections/results.json"}:
        proof = json.loads(source)
        return ", ".join(f"{key}={value}" for key, value in proof["summary"].items())
    ran = re.findall(r"(?m)^Ran (\d+) tests? in ([\d.]+)s", source)
    final = re.findall(r"(?m)^(OK(?: \(.*\))?|FAILED \(.*\))$", source)
    if ran and final:
        return f"{final[-1]}: {ran[-1][0]} tests, {ran[-1][1]} seconds"
    counts = dict(re.findall(r"(?m)^[#ℹ] (tests|pass|fail|skipped) (\d+)", source))
    if counts:
        return ", ".join(f"{key}={value}" for key, value in counts.items())
    return "See command exit code and full log"


findings = [
    ("SQLITE-01", "MEDIUM", "B", "Admin people export crashed on customers without a contractor", "The current SQLite snapshot reproduces AttributeError on a legitimate nullable Customer.contractor. Preserve the customer row and export blank contractor cells when unassigned; owned-customer name/mobile behavior and admin-only authorization remain intact. No ownership was inferred or changed.", "quotations/views.py AdminPeopleExportView; Admin dashboard workbook download", "sqlite-corrections-verified.log", "No schema change; historical accounting issues remain separate"),
    ("SQLITE-02", "MEDIUM", "B", "Forbidden booking GET could change expired booking status", "Customer, Admin and Support received 403 only after global expiry updates ran. Three failing regressions reproduced the unintended changes. Check marketplace roles before housekeeping; permitted contractor/painter expiry behavior and existing mark_seen semantics remain unchanged. Earlier booking 500s in enforced read-only checks were guard-triggered GET side effects, not missing columns.", "jobs/views.py ApplicatorBookingListCreateView.get; booking/nav notification consumers", "sqlite-corrections-verified.log", "No schema change; existing GET side effects exercised only on disposable copies"),
    ("SQLITE-03", "MEDIUM", "C", "Locked saved calculation appeared as Draft with content mutation controls enabled", "Real record 99 is LOCKED with no submitted_at. Calculator headers and controls previously used only the timestamp. A common state helper now displays the authoritative status and blocks room/surface/deduction edits for locked records. The backend explicitly permits submission acknowledgement on locked content; that action is preserved, as are completed-record editability, viewing, PDF, summaries and quotation reuse. Read-only room navigation is labeled View Measurements. Initial browser expectation that Submit must also be disabled was incorrect and is retained in red evidence; the explicit API policy and a real disposable-copy POST verify the corrected expectation.", "MeasurementCalculator.jsx AreaList/AreaDetail/dialog/content guards; measurementEditState.js; unchanged PropertyMeasurementSubmitView.measurement_allows_locked", "sqlite-browser/locked-green/results.json", "No business-data/schema changes; native device behavior remains NOT VERIFIED"),
    ("SQLITE-04", "LOW", "B", "Concurrent employee overview implementation observed and retained", "A new employee overview source expectation initially failed while its implementation was arriving in the shared workspace. The concurrent EmployeePayrollWorkspace now connects wage, bonus and leave tables to the backend payroll response. This audit did not edit that implementation or its tests. Latest stable-source frontend execution passes all 195 tests; the earlier one-failure checkpoint remains retained. Separate actual snapshot/browser reads verify the rendered section handoffs. This was not a missing SQLite table/column, and read navigation does not establish complete payroll workflow correctness.", "InHouseApplicators.jsx Directory; EmployeePayrollWorkspace; EmployeeQuickActions; employee-directory-ui.test.mjs", "sqlite-browser/employee-sections/results.json", "Observed concurrent work; full payroll write/policy verification remains within broader audit gates"),
    ("PROP-01", "MEDIUM", "C/D", "Failed measurement requests hid a healthy property overview", "Initial read-only reproduction of property 59: property GET 200; measurement GETs failed on missing edit_revision. Promise.all made the entire page unavailable. Load the property independently of dependent sections; future measurement failures show an unavailable state with retry rather than empty history. Customer-directory failures are also separate. MEAS-04 subsequently restores legacy measurement reads; no revision is invented and no migration is activated.", "frontend/src/pages/PropertyDetail.jsx; utils/propertyDetailLoad.js; property/measurement GET consumers", "property-59-unavailable-browser.json", "OPEN HIGH activation gate for editing; reads restored by MEAS-04"),
    ("MEAS-04", "HIGH", "D", "Readers selected new measurement columns before schema activation", "Current code selected edit_revision and replay metadata absent from existing tables, causing 500 on saved calculation, room and surface reads. A request-scoped schema check defers only the known additive fields. Existing totals, deductions, linked two-sided components, saved version and PDFs remain authoritative; missing revision is null. No process-global schema cache persists across activation. Backend content mutations return 503 without partial writes while columns are absent; web and mobile contracts recognize nullable revisions and web editing controls are disabled. Schema-ready revision/concurrency behavior is preserved.", "quotations/measurement_storage.py; measurement serializers/views/mutations; professional_pdf.py; PropertyDetail and MeasurementCalculator", "measurement-read-compatibility-final.log", "Read-only legacy compatibility only; editing/replay activation remains separately gated"),
    ("MEAS-05", "MEDIUM", "C", "Saved calculator room-list rendering referenced missing pendingRoomName prop", "Opening a saved calculation exposed ReferenceError: pendingRoomName is not defined. Pass the existing parent queue state to AreaList. Actual browser regression now opens saved measurements, shows room totals, preserves read-only controls and obtains a real PDF.", "frontend/src/pages/MeasurementCalculator.jsx parent → AreaList handoff", "property-59-saved-browser.json", "No database activation or data adjudication"),
    ("ATT-01", "HIGH", "C", "Unlinked legacy earnings did not block attendance accrual", "Create legacy EARNING for member/date, then approve or enter attendance: duplicate payable was possible. All contractor, bulk, review and correction writers now call the same service under the membership lock; overlap returns 409 and rolls back without touching history.", "jobs/attendance.py; jobs/views.py; contractor and painter attendance clients", "attendance-green.log", "No policy or historical adjustment"),
    ("ATT-02", "MEDIUM", "C", "Attendance timestamp precondition raised NameError or parser errors", "Supplying expected_marked_at reached missing parse_datetime. Import and controlled malformed/stale timestamp conflict now cover current, malformed and stale input.", "jobs/views.py attendance mutation endpoints", "attendance-green.log", "None"),
    ("HIRE-01", "HIGH", "C", "Manual assignment and confirmation could double-book a painter", "Reproduced overlapping IN_PROGRESS assignment and simultaneous manual/manual, manual/hiring and pending/pending confirmation. Lock global worker rows in sorted order before schedule rows, refetch and recheck overlap and terminal states. Provenance and saved wage terms remain attached; no permanent employment is created for freelancers.", "jobs/views.py WorkSchedulePainterView, HiringOutcomeScheduleAssignmentView, WorkScheduleAcceptView", "hiring-green.log", "Activation of pre-existing hiring/history migrations"),
    ("FIN-01", "HIGH", "C/D", "Customer payment writers differed on retries, locks and payload conflicts", "Same key with changed money/source was silently reused; competing writes could use stale balances. Canonical finite money validation, transaction key lock, locked invoice and ledger-derived total now govern both entry points. Same request replays original; changed payload returns 409; omitted-date retries survive midnight.", "quotations/payments.py; billing/views.py revenue receipt adapter; quotations/views.py invoice payment API", "review-corrections-green.log", "Existing idempotency/source-link migrations require review"),
    ("FIN-02", "HIGH", "D", "Invoice summary PATCH bypassed payment ledger and could overwrite paid totals", "Aggregate amount_paid changes were unrecorded; an unlocked content save could overwrite a concurrent payment. Lock invoice and translate compatible increases to one ledger delta; repeated same aggregate is a no-op, decreases conflict. Content edits derive totals from entries; invoices with money cannot be deleted. Unreconciled paid summaries block new allocation.", "quotations/views.py InvoiceDetailView; legacy invoiceSavePayload callers", "invoice-compatibility-v2.log", "Historical accounting adjudication remains separate"),
    ("FIN-03", "HIGH", "D", "Legacy source allocation could be deleted or synced inconsistently", "A payment with a historical canonical source note but null source FK could be deleted. Recognize exact schedule/receipt notes against actual source records without populating FKs. Source adapters refresh caller totals; ledger sums are not capped away when invoice content is reduced.", "quotations/payments.py is_source_allocation; record_advance_payment; record_project_receipts; payment DELETE", "review-corrections-green.log", "11 exact legacy matches preserved; no backfill"),
    ("FIN-04", "MEDIUM", "C", "Web invoice/subcontract payment retry did not retain a request key", "Drop response after real commit, then retry: old UI could post again. Shared payment sender retains key through uncertain errors and prevents overlapping submissions; both UI callers retain compatible endpoints.", "frontend/src/utils/paymentRequest.js; Invoices.jsx; SubcontractBillingPanel.jsx", "web-payment-green.log", "Browser proof is tracked separately below"),
    ("SUB-01 / INV-FIN-001", "HIGH", "C", "Subcontract payments used stale cached invoice balance", "Two preloaded payment requests could both pass checks and overwrite totals. Refetch and lock invoice, derive ledger totals, validate finite money/date, optional durable key and payload-aware replay. Cross-actor conflicts do not disclose private details; midnight replay retains original date.", "outsourcing/workflow.py record_payment; serializers; WorkOrderPaymentView", "subcontract-regression-complete.log", "0006 payment-key migration prepared only"),
    ("SUB-02 / INV-FIN-002", "HIGH", "C", "Concurrent invoice creation and stale work-order transitions", "Two requests could both pass one-invoice check; stale transitions could repeat events/reopen completed work. Lock parent work order and recheck state before creation/transition/correction; do not impose a destructive new historical uniqueness constraint.", "outsourcing/views.py WorkOrderInvoiceView; workflow.py transition/correction", "subcontract-regression-complete.log", "Unlinked historical scopes retained"),
    ("MEAS-01", "HIGH", "B/C", "No atomic saved-content revision across child measurement writes", "Two offline edits could overwrite the same source. Add edit_revision separately from saved version, lock parent and compare/increment in one transaction across room/surface/opening/combined/metadata/delete paths. Stale revision returns 409 with rollback. No-op and acknowledged create replay do not advance it.", "quotations/measurement_mutations.py; measurement views/serializers; mobile capture and replay", "measurement-edge-final.log", "0124 and 0126 review and activation; default replay off"),
    ("MEAS-02", "HIGH", "D", "Offline retry could acquire an untrustworthy revision or lose dependency ordering", "Legacy queue rows and original create retries could be rebased from current server state. Persist acknowledged revision/dependency chain in SQLite; account-scoped single-flight replay, auth expiry, retry/backoff, restart recovery and immutable original creation fingerprint. Legacy unknown rows require review; online legacy null-parent openings remain supported.", "mobile/src/core/offlineQueue.ts and offlineSync.ts; MeasurementsScreen.tsx; backend room/surface create replay", "mobile-final-tests.log", "No native SQLite/device proof; replay remains disabled"),
    ("MEAS-03", "MEDIUM", "C", "Measurement malformed timestamps and nullable create input broke compatibility", "Impossible dates raised 500 or passed on a no-op; original create retry after rename compared mutable state. Controlled conflict, immutable request key and normalized original fingerprint preserve replay; nullable empty numeric fields stay compatible. Quotation create/update revalidate and freeze measurement source under its lock.", "measurement_mutations.py; MeasurementSurfaceDetailView; QuotationSerializer source locking", "measurement-edge-final.log", "Legacy fingerprint/acknowledgement stays unknown"),
    ("QUOTE-01", "MEDIUM", "C", "Unordered PostgreSQL quotation items appeared to lose edited line content", "Related rows changed order after updates, moving line discount/spec/custom product expectations to another item. Explicit stable id ordering preserves identity; stronger persisted-by-ID checks confirm values. PDF fallback also stopped reading nonexistent surface_type on ordinary items.", "QuotationItem.Meta; professional_pdf.py; test_paint_areas_master.py", "quotation-corrections-green.log", "0125 ordering migration is model-state-only"),
    ("SCOPE-01", "MEDIUM", "C", "Scope reference sequence depended on global primary key", "References skipped per-project numbering after unrelated rows. Allocate the next SC reference within locked quotation; serialize scope source synchronization and sort order. Preserve every existing reference.", "ProjectScope.assign_reference/save; scope create/sync paths", "backend-final-v3.log", "12 unlinked stored scopes are not reconciled"),
    ("PG-01", "HIGH", "C", "Nullable joined rows broke FOR UPDATE on PostgreSQL", "SQLite did not expose PostgreSQL outer-join lock errors. Lock only owning row using OF self in invitation, sharing, contact/customer, work-change, hiring and measurement paths; retain existing related-data permission checks.", "accounts/views.py; call_inbox/views.py; jobs/views.py; quotations/views.py", "backend-final-v3.log", "Local PG 18.4 only; production DB unknown"),
    ("CRM-01", "MEDIUM", "C", "Saved-contact query combined distinct and non-distinct branches", "include_saved identity lookup raised TypeError. Match distinct semantics before combining authorized and private-saved query branches.", "quotations/views.py customer include_saved query", "backend-final-v3.log", "None"),
    ("DUP-01", "LOW", "A", "Adjacent identical mobile attendance synchronization effect", "Baseline runtime hook executed the same tab update twice. Retain one effect; real hook regression confirms one update.", "mobile/src/screens/PainterWorkspaceScreen.tsx; role.tsx route consumer", "mobile-final-tests.log", "1 duplicate group; 1 redundant copy removed"),
    ("TEST-01", "MEDIUM", "B", "Test harness masked PostgreSQL behavior or depended on prior state", "Explicit streaming-response close terminated outer TestCase PG connection; assert streamed PNG bytes instead. Catch backend-independent DatabaseError for intentional missing column. Use actual generated work-order ID. Replace fake invoice mocks with real transactional API history and declare free-plan fixture after --keepdb flush. No production permission weakened.", "accounts/test_business_settings.py; jobs/test_employee_schema_regression.py; outsourcing/tests.py; invoice/billing tests", "backend-final-v3.log", "These are test corrections, not production defects"),
    ("INV-DATA-001", "HIGH", "B", "Stored invoice 5 paid cache differs from ledger", "Read-only cache is 46108.50, payment ledger sum 47108.50. Difference 1000.00; neither source is declared correct by inference. No record changed.", "inventory.json database_audit.checks.invoice_cached_paid_mismatch", "inventory-final.log", "OPEN: authorized accounting reconciliation"),
    ("INV-DATA-002", "MEDIUM", "B", "Stored completed assignment 41 has no completion timestamp", "Read-only status/timestamp mismatch. No date fabricated and no status changed.", "inventory.json database_audit.checks.completed_assignment_missing_timestamp", "inventory-final.log", "OPEN: historical owner review"),
]

lines = ["# Bharath Apps application audit", "", "Audit date: 17 October 2026. Single master report, module inventory and issue tracker for the approved correction plan.", "",
"## Database authority correction", "",
"**The user confirms PostgreSQL is the application database.** Local `backend/db.sqlite3` inspections and SQLite-copy browser checks below are separate compatibility evidence; they do not establish the active PostgreSQL database's schema, records or health. Previous SQLite results must not be described as verification of the application's PostgreSQL target. PostgreSQL test results in this report use the explicitly isolated audit cluster, not the business database.", "",
"The audit tool shell currently has no `DATABASE_URL`, so a fresh import of `config.settings` falls back to SQLite. That identifies this shell's configuration only; it does not identify the running Django service's environment. Further application diagnosis must first establish the running service's PostgreSQL target and use enforced read-only access. Do not use the SQLite fallback as the application database, change database routing, or activate migrations to resolve this configuration uncertainty.", "",
"## Status", "", "**Confirmed code corrections verified; the broader application audit remains open. This is not an application-complete signoff.** Corrections are in the working tree. Historical ambiguity, activation boundaries and incomplete verification remain visible below. No push or deployment is included.", "",
"## Current SQLite follow-up", "",
"The local database has changed since the original audit checkpoint. Fresh read-only inspection now finds **no missing model columns/tables and no unapplied source migration records**. Runtime introspection covers 110 models including automatic relation models. This records the observed local schema; this audit did not activate it, and production readiness remains NOT VERIFIED. Earlier missing-schema statements and legacy read-only browser evidence below describe their captured checkpoints.", "",
"Fresh data inspection executes all **45 checks**, with quick-check `ok` and zero foreign-key violations. The 11 legacy allocation matches, 12 unlinked scopes, invoice 5 paid-cache/ledger discrepancy of 1,000.00 and assignment 41 missing completion timestamp are revalidated and preserved. Evidence: " + artifact(current_sqlite_path.name) + " / " + artifact("sqlite-runtime-schema-check.json") + ".", "",
"A broad GET pass covers **674 requests** across public access and all five roles, including sampled existing property, measurement, customer, invoice, schedule, workforce and subcontract details. Enforced read-only execution distinguishes GET housekeeping writes from genuine failures; a writable disposable copy permits those existing side effects without touching the source. The before-fix copy reproduces one Admin export crash. Final outcomes, HTTP denials and limits are retained in " + artifact("sqlite-api-read-check.json") + " / " + artifact("sqlite-api-copy-check.json") + ". HTTP 400/401/403/404/405 results are retained, not relabeled as successful operations. This is GET coverage, not complete write-workflow verification.", "",
"Live backend and Vite-proxied property 59 reads return 200 with available editing metadata and four saved calculations: " + artifact("sqlite-live-property-check.json") + ". Browser follow-up and screenshots: " + artifact("sqlite-browser/results.json") + ". No browser write workflow, native device, production database or deployment is certified by these checks.", "",
"The invoice page initially shows zero under its **Last 7 days** default; choosing **All dates** reveals one invoice in the same snapshot. This is a filter result, not missing database rows. Evidence: " + artifact("sqlite-browser/focused/results.json") + ". Source hash changes during the copy/browser checks reflect concurrent local activity: these tools only open the business source read-only. Existing GET side effects may change disposable copies, as explicitly recorded.", "",
"The saved calculator also reproduced a locked-record UI mismatch despite successful APIs. Its status and content edit controls now follow backend locking rules; submission acknowledgement remains permitted. Regression evidence before/after: " + artifact("sqlite-browser/locked-red/results.json") + " / " + artifact("sqlite-browser/locked-green/results.json") + ". Disposable-copy API verification proves locked submission 200, blocked content mutation 400 and no-op retry 200 without changing content or LOCKED status: " + artifact("sqlite-locked-submission-policy.json") + ". Backend corrections run seven focused cases on each SQLite and PostgreSQL.", "",
"Frontend execution initially passed 194 tests, then discovered a new employee overview expectation while concurrent implementation was arriving (195 tests: 194 pass, one failure). That failed checkpoint remains in " + artifact("sqlite-followup-frontend-policy-results.json") + ". The concurrent component and matching route integration are preserved, with actual section/browser evidence in " + artifact("sqlite-browser/employee-sections/results.json") + ". Latest execution passes **195/195 tests and 8/8 contracts**, with typecheck/lint/build exit 0 and no frontend source hashes changing during the run: " + artifact("sqlite-followup-frontend-current-results.json") + ". This audit did not edit employee production code or its assertions.", "",
"## Preservation and environment", "",
"- Branch `fix/phase1-identity-permissions-20261016`; 445 starting modified/untracked status entries preserved. No reset, stash, clean or workspace replacement.",
"- Starting status, index/worktree patches and 6,607 file hashes: " + ", ".join(artifact(x) for x in ["starting-status.txt", "starting-worktree.patch", "starting-index.patch", "starting-file-hashes.json"]) + ". Audit outputs are ignored.",
"- Business SQLite access uses URI `mode=ro` and `PRAGMA query_only=ON`. Integrity/FK checks do not prove business workflow correctness.",
"- PostgreSQL 18.4: fresh `output/application-audit/postgres-zmc9g8cm/data`, loopback port 59364, temporary test credentials. Installed cluster and business database were not selected. Test database names start `test_bharath_audit_`. The disposable cluster was stopped after verification; files and logs remain in ignored audit output (`postgres-stop.log`).",
"- Test runner rejects non-audit host/port, isolates media and static manifests. Main suite uses a test-only fast password hasher; authentication also runs with normal configured hashing.",
"- Existing reports remain context: source inventory links existing docs and QA assets; they are not counted as fresh runtime evidence.", "",
"## Inventory and connection map", "",
f"Six Django apps; {inventory['counts']['business_modules']} business modules; {inventory['counts']['concrete_models']} concrete models; {inventory['counts']['api_route_patterns']} API patterns / {inventory['counts']['api_route_methods_excluding_implicit_HEAD_OPTIONS']} explicit method pairs; {inventory['counts']['frontend_route_patterns']} React route patterns ({inventory['counts']['frontend_production_route_patterns']} production), 63 navigation entries; 15 native route files and 9 native screen components.", "",
"The machine-readable " + artifact("inventory.json") + " includes every model, serializer, service, Python symbol, route/method, web/mobile source reference, navigation role and duplicate candidate. Static reachability is not runtime proof. Endpoint details and source maps are retained there; this matrix includes all module-level paths.", "",
"| MODULE | PURPOSE | DATA MODEL | API | WEB PAGE | MOBILE SCREEN | CONNECTED MODULES | DUPLICATION RISK |", "|---|---|---|---|---|---|---|---|"]
for row in inventory["module_inventory"]:
    copy = dict(row)
    copy["DATA_MODEL"] = [value.replace(".models.", ".") for value in row["DATA_MODEL"]]
    lines.append("| " + " | ".join(cell(copy[key]) for key in ["MODULE", "PURPOSE", "DATA_MODEL", "API", "WEB_PAGE", "MOBILE_SCREEN", "CONNECTED_MODULES", "DUPLICATION_RISK"]) + " |")
lines += ["", "### Role and mobile boundaries", "",
"Web includes public, Contractor, Painter, Customer, Admin and Support capabilities. Menu visibility is presentation; backend authorization is the security boundary. ProtectedRoute authenticates users, so direct-route tests must also verify API denial.", "",
"Expo is the field companion: Contractor capture/schedules/attendance and Painter hiring/assignments/earnings. Customer/Admin/Support native routes are connected placeholders, not full native workspaces. Public registration/recovery/share and several management modules have no native equivalents by current design; this is distinct from a broken API integration. Mobile deduction entry remains a documented limitation. Measurement replay remains default-off.", "",
"## Duplicate classification and canonical ownership", "",
"**A:** true same-purpose duplicate; **B:** legitimate separate purpose; **C:** shared functionality; **D:** compatibility path. Callers, imports/routes, permissions and historical uses were inspected before removal. No module or route was deleted based only on similar names.", "",
"| Candidate group | Class | Callers and evidence | Canonical decision |", "|---|---|---|---|"]
for row in inventory["duplicate_candidate_groups"]:
    decision = row["canonical_recommendation"]
    if row["id"] == "attendance-effect":
        decision = "One canonical ATTENDANCE effect retained in PainterWorkspaceScreen; runtime hook regression verifies one tab update."
    elif row["id"] == "invoice-receipt-entry":
        decision = "quotations/payments.py create_invoice_payment now owns equivalent posting checks and locking; both API routes remain compatible adapters."
    elif row["id"] == "lead-opportunity":
        decision = "Lead remains the canonical data lifecycle. Retain both route presentations; no proven behavior drift justifies deleting either view."
    lines.append("| " + " | ".join(cell(value) for value in [row["title"], row["classification"], row["callers"] + row["evidence"], decision]) + " |")
lines += ["", "Confirmed A duplication: **1 group, 1 redundant implementation copy removed** (mobile attendance effect). C consolidations are reported separately: attendance posting/rate calculation and equivalent customer invoice payment writers now share canonical services; web payment request handling also shares one helper. Lead and Opportunity views retain their distinct presentation contracts on canonical Lead data. Independent employee, customer and subcontract ledgers and quotation snapshots remain separate.", "",
"## Read-only business-data findings", ""]
db = inventory["database_audit"]
lines += [f"Initial audit snapshot unchanged during that audit: **{db['database_file_unchanged']}**; before/after SHA-256 `{db['sha256_after']}`. Initial quick check: `{db['quick_check']}`; foreign-key violations: **{db['foreign_key_check_count']}**. Full `PRAGMA integrity_check` at that checkpoint also returned `ok`: " + artifact("business-integrity-final.json") + ". These counts/hashes describe the captured checkpoint, not a permanent certification of the live database.", "",
"Subsequent property debugging found that the live file differs from the initial audit snapshot: " + artifact("property-source-observation.json") + ". Browser verification now reads a consistent SQLite backup through enforced read-only connections while normal local activity can continue. No source database write, migration, restore or backfill was performed by this correction. Earlier data findings below require fresh revalidation before activation or historical adjudication.", "",
"- 39 checks executed; 6 checks skipped because source-required tables/columns are absent. Exact identity/contact/membership/attendance/assignment key duplicates and matching earning/payment signature groups checked: zero. This does not adjudicate semantically similar records.",
"- Revalidated 11 exact legacy payment allocation matches; retain note recognition and null source links without a backfill.",
"- Revalidated 12 unlinked subcontract scopes, IDs 1–10, 17, 18. Never infer accepted-scope references from descriptions, quantity, date or position.",
"- Invoice 5 cached paid 46108.50 versus ledger 47108.50: OPEN HIGH accounting review. Completed assignment 41 lacks completion timestamp: OPEN MEDIUM historical review.",
f"- {len(db['schema_gaps'])} model schema gaps. Unapplied source migrations: " + "; ".join(f"{r['app']}: " + ", ".join(r['source_migrations_absent_from_history']) for r in db["migration_gaps"]) + ". Existing-data workflow compatibility is not established until reviewed activation and historical checks.", "",
"## Finding tracker", "",
"Each finding below gives reproduction/root cause, affected callers, bounded correction, regression evidence and remaining dependency. **Fixed in code** does not mean target database activation, device verification or deployment. Current local schema presence is observed independently; no business migration was performed by this audit. Historical findings remain OPEN and unfixed by design.", "",
"| ID | Severity / class | Finding and reproduction / correction | Affected callers | Test evidence | Remaining dependency |", "|---|---|---|---|---|---|"]
for key, severity, classification, title, explanation, callers, log, dependency in findings:
    lines.append(f"| {cell(key)} | {severity} / {classification} | **{cell(title)}**. {cell(explanation)} | {cell(callers)} | {artifact(log)}: {cell(result(log))} | {cell(dependency)} |")
lines += ["", "### Independent finding states", "",
"| ID | Fixed in code | Tested | Database activated | Device verified | Deployed |", "|---|---|---|---|---|---|"]
for key, severity, classification, title, explanation, callers, log, dependency in findings:
    historical = key.startswith("INV-DATA")
    activation = "N/A — no schema change" if key.startswith("SQLITE-") else ("NO reconciliation" if historical else local_activation)
    fixed = "Concurrent implementation observed" if key == "SQLITE-04" else ("NO — historical review" if historical else "YES")
    lines.append(f"| {cell(key)} | {fixed} | {'Read-only evidence; no reconciliation' if historical else cell(result(log))} | {activation} | {'N/A' if historical else 'NOT VERIFIED'} | NO |")
lines += ["", "Independent source review identified the unlocked invoice summary writer, legacy null-parent opening failure, mutable creation keys/replay comparison and malformed timestamp exception. Each received a bounded correction and runtime regression. Security review found no confirmed cross-account exposure within those reviewed paths; this is not a complete security signoff for all endpoints."]
lines += ["", "### Retained failing reproductions", "",
"| Finding | Before-correction evidence | Recorded outcome |", "|---|---|---|"]
for key, log in [
    ("SQLITE-01 nullable contractor export", "sqlite-admin-export-red.log"),
    ("SQLITE-02 forbidden booking GET mutation", "jobs-booking-permission-red.log"),
    ("SQLITE-03 actual locked calculator badge and enabled controls", "sqlite-browser/locked-red/results.json"),
    ("MEAS-04 missing-column reads/writes/permissions", "measurement-legacy-read-red.log"),
    ("MEAS-05 actual saved calculator render error", "measurement-saved-browser-final.log"),
    ("PROP-01 actual property 59 browser: healthy overview hidden by failed measurement dependencies", "property-59-browser-red.log"),
    ("ATT-01/02", "attendance-red.log"), ("HIRE-01", "hiring-red.log"),
    ("FIN-01/03", "payments-red.log"), ("FIN-02", "invoice-summary-review-red.log"),
    ("FIN-03 legacy allocation", "workflows-legacy-red.log"), ("FIN-04", "web-payment-red.log"),
    ("SUB-01/02", "subcontract-red-final.log"), ("MEAS-01", "measurement-red.log"),
    ("MEAS-02", "mobile-queue-red.log"), ("MEAS-03", "measurement-review-edge-red.log"),
    ("QUOTE-01", "quotation-corrections-red.log"),
]:
    lines.append(f"| {key} | {artifact(log)} | {cell(result(log))} |")
lines += ["", "## Verification ledger", "",
"Commands and original exit codes are retained in " + ", ".join(artifact(n) for n in ["backend-baseline-result.json", "frontend-baseline-results.json", "mobile-baseline-results.json", "backend-final-result.json", "backend-final-v2-result.json", "backend-final-v3-result.json", "browser-final-result.json", "client-final-results.json"]) + ". Failed attempts remain retained; none are relabeled as passes. Complete totals below are suite totals, not sums of overlapping focused runs.", "",
"Django final accounting: main suite 678 cases, plus one new attendance correction-race case added after main collection and executed in the two-case focused concurrency run (one overlapping approval case). Current discovery is 679; discovery itself is not execution evidence. See " + artifact("final-test-accounting.json") + ". Workspace preservation check: 6,607 baseline files remain present; content changes and new files are listed in " + artifact("workspace-final-delta.json") + ".", "",
"| Verification | Result | Exact evidence |", "|---|---|---|"]
for title, log in [
    ("SQLite export, booking permission and lifecycle corrections", "sqlite-corrections-verified.log"),
    ("PostgreSQL regressions for SQLite follow-up corrections", "sqlite-followup-postgres-verified.log"),
    ("Six-role/public SQLite GET copy verification", "sqlite-api-copy-check.json"),
    ("Current SQLite contractor navigation smoke", "sqlite-browser/results.json"),
    ("Current SQLite invoice filter and saved-calculation browser follow-up", "sqlite-browser/focused/results.json"),
    ("Locked measurement controls/browser responsive regression", "sqlite-browser/locked-green/results.json"),
    ("Latest stable-source React tests including employee overview and measurement lock state", "sqlite-followup-frontend-current-tests.log"),
    ("Retained intermediate React failure while employee implementation was arriving", "sqlite-followup-frontend-policy-tests.log"),
    ("Earlier passing React checkpoint, including measurement lock state", "sqlite-followup-frontend-tests.log"),
    ("Latest React contract tests", "sqlite-followup-frontend-contracts.log"),
    ("Current React contract tests", "sqlite-followup-frontend-current-test-contracts.log"),
    ("Concurrent employee overview actual browser section reads", "sqlite-browser/employee-sections/results.json"),
    ("Six-app PostgreSQL baseline", "backend-baseline.log"),
    ("First final PostgreSQL run (retained failures)", "backend-final.log"),
    ("Intermediate PostgreSQL rerun (temporary invoice fixture errors retained)", "backend-final-v2.log"),
    ("Latest final PostgreSQL suite plus whole-journey API tests", "backend-final-v3.log"),
    ("Normal configured password hashing/authentication", "authentication-final.log"),
    ("Attendance focused corrections", "attendance-green.log"),
    ("Attendance approval and correction independent-connection races", "attendance-correction-race-final.log"),
    ("Hiring/confirmation independent-connection races", "hiring-green.log"),
    ("Customer finance and whole API journeys focused", "review-corrections-green.log"),
    ("Invoice editing and subscription fixture checks", "invoice-compatibility-v2.log"),
    ("Subcontract complete regressions", "subcontract-regression-complete.log"),
    ("Measurement edge/revision tests", "measurement-edge-final.log"),
    ("Quotation ordering/PDF correction tests", "quotation-corrections-green.log"),
    ("React executable tests", "frontend-final-tests.log"),
    ("Property-load correction: latest React executable tests", "property-59-frontend-tests.log"),
    ("Property 59 actual API browser regression, enforced read-only SQLite", "property-59-readonly-browser.json"),
    ("Legacy measurement reads, quotation suite and whole API journeys after compatibility fix", "measurement-read-compatibility-final.log"),
    ("Latest real saved-calculation browser view, PDF, read-only controls and responsive widths", "property-59-saved-browser.json"),
    ("Property fallback when measurement section is deliberately unavailable", "property-59-unavailable-browser.json"),
    ("Latest frontend tests after read compatibility and room-list render correction", "measurement-compatibility-frontend-final-tests.log"),
    ("Latest frontend contracts after nullable revision shape", "measurement-compatibility-frontend-final-contracts.log"),
    ("Expo tests after nullable revision annotations", "measurement-compatibility-mobile-tests.log"),
    ("React contract tests", "frontend-final-contracts.log"),
    ("Expo executable tests, persistent queue and capture", "mobile-final-tests.log"),
    ("Latest real Python Playwright journeys", "browser-final-v4.log"),
]:
    lines.append(f"| {title} | {result(log)} | {artifact(log)} |")
lines += ["| React typecheck / lint / production build | Exit 0; 26 lint warnings retained, principally Fast Refresh exports | " + " / ".join(artifact(n) for n in ["frontend-final-types.log", "frontend-final-lint.log", "frontend-final-build.log"]) + " |",
"| SQLite follow-up exact commands and child-process exit codes | Structured subprocess capture; initial PowerShell stderr-redirection invocations returned shell exit 1 despite OK test summaries, retained and superseded by verified runs | " + artifact("sqlite-followup-verification.json") + " |",
"| SQLite follow-up final frontend verification | 195/195 tests, 8/8 contracts; typecheck/lint/build exit 0; source hashes stable during run. Earlier one-failure checkpoint retained. Builds are supporting checks | " + artifact("sqlite-followup-frontend-current-results.json") + " / " + artifact("sqlite-followup-frontend-policy-results.json") + " |",
"| Property-load correction typecheck / lint / build | Exit 0; exact commands and exit codes retained | " + artifact("property-59-verification.json") + " |",
"| Saved measurement compatibility: frontend typecheck/lint/build and mobile typecheck | Exit 0; exact commands, counts and logs retained | " + artifact("measurement-compatibility-frontend-final-results.json") + " / " + artifact("measurement-compatibility-mobile-results.json") + " |",
"| Live localhost:5173 property 59 GETs | Property, rooms, surfaces and saved records return 200; schema capability present | " + artifact("property-59-live-server-check.json") + " |",
"| Expo typecheck / Android export | Exit 0; supporting checks only | " + " / ".join(artifact(n) for n in ["mobile-final-types.log", "mobile-final-export.log"]) + " |",
"| Additive schema migration round trip | PASS in newly created disposable DB; synthetic legacy version 7/content preserved, revision initialized 0, old acknowledgement remains null; no model drift. Existing development-email warning accounts.W001 recorded | " + artifact("schema-review-result.json") + " / " + artifact("schema-review.log") + " |",
"| Production-equivalent database | NOT VERIFIED: provider/version/config/backup/restore/target identity unknown | Local PG 18.4 is not production verification |",
"| Native Android install/restart/network transitions | NOT VERIFIED: no available device/emulator | Export does not verify native execution |", "",
"### Exact repeatable commands", "", "Run from repository root. The audit cluster is stopped. First run `backend/.qa-venv/Scripts/python.exe qa/application_audit_run.py postgres-start` to create a fresh disposable cluster and connection artifact. Never substitute the business DB URL. Stop only the disposable cluster afterward with `postgres-stop`.", "", "```powershell",
"backend/.qa-venv/Scripts/python.exe qa/application_audit_run.py backend accounts jobs quotations outsourcing billing call_inbox qa.application_audit_workflows --name corrections --keepdb --verbosity 2",
"backend/.qa-venv/Scripts/python.exe qa/sqlite_api_read_check.py",
"backend/.qa-venv/Scripts/python.exe qa/sqlite_api_read_check.py --allow-snapshot-writes",
"backend/.qa-venv/Scripts/python.exe qa/sqlite_regression_run.py quotations.test_admin_people_export jobs.test_booking_read_permissions jobs.tests.ApplicatorBookingLifecycleTests",
"backend/.qa-venv/Scripts/python.exe qa/application_audit_run.py backend quotations.test_admin_people_export jobs.test_booking_read_permissions jobs.tests.ApplicatorBookingLifecycleTests --name corrections --keepdb --verbosity 2",
"backend/.qa-venv/Scripts/python.exe qa/sqlite_browser_read_check.py",
"backend/.qa-venv/Scripts/python.exe qa/sqlite_browser_read_check.py --focused",
"backend/.qa-venv/Scripts/python.exe qa/sqlite_browser_read_check.py --assert-locked --artifact locked-green",
"backend/.qa-venv/Scripts/python.exe qa/sqlite_locked_measurement_check.py",
"backend/.qa-venv/Scripts/python.exe qa/application_audit_run.py backend accounts.tests.AuthenticationApiTests --normal-hashing --name authentication --keepdb --verbosity 2",
"backend/.qa-venv/Scripts/python.exe qa/application_audit_browser_workflows.py",
"backend/.qa-venv/Scripts/python.exe qa/application_audit_inventory.py",
"backend/.qa-venv/Scripts/python.exe qa/application_audit_report.py",
"# Schema script creates a fresh named audit DB and refuses to reuse it:",
"backend/.qa-venv/Scripts/python.exe qa/application_audit_schema.py",
"# Frontend and mobile exact commands/cwd/expanded test paths: client-final-results.json",
"```", "",
"### Workflow and permission evidence boundaries", "",
"Whole-journey real API fixture covers customer/lead → property → measurement submission → quotation → customer acceptance → mutually confirmed schedule → assignment → advance/request/submission/confirmation → painter attendance → contractor approval → completion → invoice → remaining payment. It verifies duplicate source/payment retries, source allocation protection and unrelated contractor denial. Separate subcontract API journey covers issue/accept/assign/painter completion/partial submission/main approval/parent quantity and independent invoice/payment ledger.", "",
"Native Python Playwright runs real Vite and an isolated Django LiveServer, proxies only to that disposable API, uses system-font fallback, records durable PostgreSQL effects and captures 360, 390, 430, 768 and 1440 widths. Covered UI segments: customer creation, invoice lost-response/retry, painter assignment/attendance, contractor approval/wage payment, and main/receiving/painter subcontract review. Project/measurement/quotation setup is via real APIs, not browser UI; these are not complete UI proofs of every step. Screenshots and result/trace artifacts are retained under `output/application-audit/browser-*`.", "",
"Independent PostgreSQL connections cover attendance approvals, hiring/manual and reschedule conflicts, invoice payment key/source conflicts and balances, subcontract completion/payment/invoice races, and same-revision measurement writes. Persistent SQLite queue tests use real disk-backed node:sqlite through an injected Expo-compatible database interface; this is not device Expo SQLite proof. Captured revision, dependency acknowledgement, restart, lost response, overlapping flush, authentication expiry, account switching and unknown legacy queue rows have executable regressions.", "",
"Permissions tested in existing/focused suites include unrelated users, owner/shared contacts, finance field privacy, main/receiving contractors, assigned painters, Admin and Support. No exhaustive positive/negative runtime matrix for every one of 423 method pairs has been established. Public external email/SMS/WhatsApp/push/payment integrations and mobile deep-link/device delivery remain unverified. Existing screenshot/demo/source-text checks are supporting evidence, not end-to-end passes.", "",
"## Final module matrix", "",
"Connection status describes inspected wiring and current schema dependency; workflow status states the level of fresh evidence. `API suite` is not a blanket end-to-end or per-operation permission pass. Historical and platform gaps apply across the connected modules.", "",
"| MODULE | DUPLICATE? | CONNECTION STATUS | WORKFLOW STATUS | DEFECT FOUND | CORRECTION | TEST RESULT |", "|---|---|---|---|---|---|---|"]
module_findings = {
"Operations administration": ("B/C", "SQLITE-01", "Preserve ownerless customer rows in Admin export", "SQLite/PG regression and existing-data read-only workbook verified; full Admin UI NOT VERIFIED"),
"Painter availability and bookings": ("B/C", "SQLITE-02", "Deny non-marketplace roles before expiry writes", "SQLite/PG regression; populated snapshot GETs and contractor navigation; full hiring UI NOT VERIFIED"),
"Employee team and attendance": ("C", "ATT-01, ATT-02", "Canonical locked attendance posting; timestamp conflict", "API workflow + UI approval; native NOT VERIFIED"),
"Employee earnings and ledger": ("B/C", "ATT-01; SQLITE-04 observed", "Preserve salary/overtime policy; append-only correction; retain concurrent overview", "API and individual wage UI; actual overview reads; historical ambiguity OPEN"),
"Hiring and applications": ("B/C", "HIRE-01", "Shared worker serialization; preserve provenance", "API/concurrency; complete hiring UI NOT VERIFIED"),
"Schedules and reschedules": ("D/C", "HIRE-01", "Locked overlap recheck; retain aliases/history", "API/concurrency and painter UI segments"),
"Painter operational assignments": ("B/C", "HIRE-01; INV-DATA-002", "Serialize creators; preserve missing historical timestamp", "API and UI handoff; historical review OPEN"),
"Measurement records": ("B/C/D", "MEAS-01/02/03/04/05; SQLITE-03", "Atomic revision; legacy reads/PDFs; room-list prop and locked-record UI corrected", "321 quotation/API regressions plus saved browser/locked-control evidence; native/production gates OPEN"),
"Quotation lifecycle": ("B/C", "QUOTE-01; MEAS-03", "Stable line order/PDF fallback; source locked", "Calculations/API journey; full UI journey NOT VERIFIED"),
"Work changes and project scopes": ("B/C", "SCOPE-01; 12 legacy scopes", "Locked local references; exact source only", "API/subcontract UI partial quantities; reconciliation OPEN"),
"Customer project invoices": ("C/D", "FIN-01/02/03/04; INV-DATA-001", "Canonical payment posting; protect history", "API/PG race; invoice retry UI tracked above; reconciliation OPEN"),
"Customer payments and project revenue": ("C/D", "FIN-01/02/03/04", "Source allocation/replay/conflict checks", "API/PG race and invoice UI segment"),
"Subcontract allocation and work orders": ("B/C", "SUB-02; 12 legacy scopes", "Lock parent; preserve exact scope provenance", "API and three-role UI; historical links OPEN"),
"Subcontract assignments and completion": ("B/C", "SUB-02", "Refetch transition state; isolate approved quantities", "API/PG race and three-role UI"),
"Subcontract commercial ledger": ("B/C", "SUB-01/02; FIN-04", "Locked ledger totals/keyed replay/one invoice", "API/PG race; billing UI full journey NOT VERIFIED"),
"Customers and CRM relationship": ("B/C", "CRM-01; PG-01", "Compatible distinct queries; bounded locks", "API suite/journey and customer-create UI"),
"Properties and property sharing": ("B/C/D", "PG-01; PROP-01; MEAS-04", "Bounded locks; independent overview; legacy saved calculations restored", "Live property 59 GETs 200 and read-only snapshot browser; editing activation/full permission matrix OPEN"),
}
for row in inventory["module_inventory"]:
    name = row["MODULE"]
    duplicate, defect, correction, workflow = module_findings.get(name, (row["DUPLICATION_RISK"].split(":")[0], "No additional confirmed defect in this pass", "Existing implementation retained", "API suite/source inventory; complete UI/native workflow NOT VERIFIED"))
    connection = "Source routes/callers connected; isolated migrated API tested"
    if name in {"Employee team and attendance", "Employee earnings and ledger", "Measurement records", "Subcontract assignments and completion", "Work changes and project scopes", "Schedules and reschedules", "Hiring and applications", "Customer project invoices", "Customer payments and project revenue", "Subcontract commercial ledger"}:
        connection += "; local schema observed present, target activation NOT VERIFIED" if local_schema_ready else "; business schema not activated"
    lines.append("| " + " | ".join(cell(value) for value in [name, duplicate, connection, workflow, defect, correction, "See verification ledger; no module-complete claim"]) + " |")
lines += ["", "## Activation states and remaining gates", "",
"| Work | Fixed in code | Tested | Database activated | Device verified | Deployed |", "|---|---|---|---|---|---|",
f"| Confirmed attendance/hiring/finance/subcontract/quotation corrections | YES | Focused evidence above; final suite tracked independently | {local_activation} | NOT VERIFIED | NO |",
f"| Measurement revision and durable offline dependency handling | YES | API/PG race/persistent queue tests; replay default-off | {local_activation} | NOT VERIFIED | NO |",
"| SQLite follow-up: nullable-owner export, forbidden booking side effects and locked calculator state | YES | Fresh SQLite/PG regressions and snapshot/browser evidence above | N/A — no schema change | NOT VERIFIED for native UI | NO |",
"| Stored invoice mismatch, unlinked scopes/allocations, missing timestamp | NO automatic reconciliation | Read-only checks only | NO | N/A | NO |",
"| Complete application workflows and all-operation permission matrix | PARTIAL coverage | NOT COMPLETE | NO | NOT VERIFIED | NO |", "",
"1. **HIGH — target readiness:** local schema/migration history now appears complete in the current read-only follow-up, independently of the earlier missing-schema checkpoint. This audit did not activate business migrations. Audit the actual production target/provider, backup/restore and migration plan before approved activation. Rollback removes acknowledgement/payment-key metadata; keep replay off.",
"2. **HIGH — historical ambiguity:** owner must adjudicate invoice 5 and exact legacy source references. Preserve 11 allocation matches and 12 unlinked scopes until explicit authorization; do not infer links or fabricate completion dates.",
"3. **HIGH — verification:** full browser customer measurement/quotation/acceptance journey, full hiring UI journey and exhaustive role-operation positives/negatives remain distinct from API-suite success. Complete missing runtime evidence before any application-complete claim.",
"4. **Platform gap:** native Android install/restart/network transitions, Expo SQLite on device, deep links and real external deliveries NOT VERIFIED. Mobile deduction capture remains intentionally absent; offline measurement replay stays disabled pending approved activation.",
"5. No production migration, business-data write/backfill, push or deployment performed. Workspace remains reviewable; unresolved HIGH items prevent a complete-application signoff.", ""]
(ROOT / "docs/application-audit.md").write_text("\n".join(lines), encoding="utf-8")
print(f"Updated docs/application-audit.md: {len(inventory['module_inventory'])} inventory and final-matrix rows, {len(findings)} finding groups")
