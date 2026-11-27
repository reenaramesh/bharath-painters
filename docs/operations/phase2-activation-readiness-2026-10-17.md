# Phase 2 activation-readiness assessment

**Assessment date:** 2026-10-17  
**Scope:** Read-only review of prepared `jobs`, `quotations`, and `outsourcing` migrations, the configured local database, current payment reconciliation, and historical subcontract-scope links.  
**Actions taken:** No migrations applied, no business rows changed, no commit, push, or deployment.

## Recommendation

**NO-GO for production/shared activation at this time.** The schema changes are additive and the local SQLite database passes integrity and foreign-key checks, but activation must wait for three gates:

1. Resolve the attendance-to-earnings overlap risk below. The local DB has an old unlinked EARNING row on the same membership/date as an attendance row. Its note is `QA earning`; it is not proven to be that day's attendance wage, so neither linking nor deleting it is safe. Current review/correction code can create a new source-linked EARNING when it sees no `source_attendance` row. Make the activation code guard against possible legacy duplicate accruals or have the business owner/accounting reviewer explicitly adjudicate the row before enabling that flow.
2. Run the 12-row subcontract reconciliation against the intended PostgreSQL database and obtain authorized decisions for records that need historical progress. Do not link them by label, room, quantity, order, or array position.
3. Identify the actual PostgreSQL provider/database, obtain a verified backup and restore rehearsal, and test the exact migration plan against a restored staging copy. This workspace has no PostgreSQL URL or PostgreSQL client tools, so production identity, version, backup status, and restore cannot be verified here.

**Local development SQLite:** conditional GO only after making/verifying a backup and after the attendance overlap guard/decision. The current DB has an EARNING overlap that must not be silently duplicated.

## Database inspected

- Django resolves the current workspace database to SQLite: `D:\projects\Bharath Painters Application\backend\db.sqlite3` (4,751,360 bytes at inspection).
- `DATABASE_URL` is unset in the inspected shell; no remote PostgreSQL connection was attempted. The repository documents Render media storage, but does not identify the current PostgreSQL service/database. A media-host reference is not evidence of the database host.
- Applied migration heads in this local DB: `jobs.0029`, `quotations.0117`, `outsourcing.0002`. The prepared Phase 2 migrations in these apps are unapplied.
- `PRAGMA integrity_check` returned `ok`; `PRAGMA foreign_key_check` returned no rows. The DB has no `-wal` or `-shm` sibling files at inspection.
- The migration executor's read-only plan contained only the following 15 migrations in dependency order: jobs `0030–0035`, outsourcing `0003–0005`, quotations `0118–0123`. `manage.py migrate --plan` did not execute them.
- PostgreSQL target version and configuration are unknown. `pg_dump`, `pg_restore`, and `psql` are not available on this machine's PATH.

## Migration review

All prepared operations add nullable/defaulted columns, new tables, foreign keys, indexes/constraints, or update Django field-choice metadata. None contains `RemoveField`, `DeleteModel`, `RenameField`, `RunPython`, or a historical-row rewrite. Rollback operations will nevertheless drop the new data written after activation; “additive” does not mean rollback is lossless.

| Migration | Operation and compatibility | Foreign-key / constraint review | Rollback and operational risk |
|---|---|---|---|
| `jobs.0030_alter_workschedulepainter_status` | Alters status choices; column type and `max_length` stay `varchar(20)`. No existing status values are rewritten. | No new DB constraint. Django choices are application validation, not a PostgreSQL enum. | Low schema risk; old readers may not recognize new status labels written by the new code. |
| `jobs.0031_link_hiring_outcomes_to_schedules` | Adds nullable source-application and source-booking FKs; old assignments remain null/unlinked. | `SET_NULL` preserves assignment rows if a source application/booking is deleted. Conditional unique constraints allow many nulls and one schedule assignment per non-null source of each type. | Dropping columns on rollback loses only links created after activation; source records and assignment rows remain. |
| `jobs.0032_attendance_approval_ledger` | Adds non-null `approval_status` with default `APPROVED`, nullable review metadata, and nullable one-to-one ledger source. Existing attendance remains and receives the default; reviewer and review time remain null. No attendance or earnings backfill occurs. | `reviewed_by` uses `SET_NULL`; one-to-one `source_attendance` uses `PROTECT`, preventing deletion of linked attendance through Django. Existing rows have null new source. | **Material data risk:** current attendance review/correction code may add an EARNING for an old attendance whose legacy ledger row is unlinked. See overlap finding. Rollback drops approval/source metadata. |
| `jobs.0033_workschedulereschedulehistory` | Creates an empty append-only schedule-history table. Existing schedule dates and legacy previous-date fields remain. | Schedule and changed-by FKs use `PROTECT`, so history can prevent deleting referenced schedules/users. | Rollback drops reschedule events written after activation. |
| `jobs.0034_attendance_earning_adjustments` | Adds nullable attendance FK for correction postings; old ledger rows remain unlinked. | FK uses `PROTECT`; multiple adjustment rows per attendance are allowed by schema. Application idempotency/locking is responsible for avoiding duplicate postings. | Rollback drops source links for adjustments. Do not roll back after postings without accounting recovery. |
| `jobs.0035_attendance_decision_history` | Creates an empty decision-history table; historical approvals cannot be reconstructed from existing reviewer/timestamp data. | Attendance and reviewer FKs use `PROTECT`. | Rollback drops decision history recorded after activation. |
| `outsourcing.0003_workorderassignment_work_completed_at_and_more` | Adds nullable worker-start/completion timestamps. Status choice update keeps `varchar(16)`; existing status values are unchanged. | No new FK or uniqueness constraint. | Rollback drops timestamps written after activation; legacy status values are preserved. |
| `outsourcing.0004_workordercompletion_approved_at_and_more` | Adds nullable approval fields and creates a new completion-scope table. Existing completion summaries/evidence remain, but no historical per-scope progress is synthesized. | `approved_by` uses `SET_NULL`; completion-scope→completion cascades; completion-scope→work-order-scope uses `PROTECT`. New table has unique completion/scope pair and nonnegative quantity checks. | Rollback drops any new per-scope reports and approval metadata. Existing generic completion submissions remain. |
| `outsourcing.0005_workordercompletionscope_completion_scope_accepted_lte_reported` | Adds a check that accepted quantity does not exceed reported quantity. The table is created in 0004 and is empty in the current pre-activation DB. | Constraint is safe for that fresh table; validate on the target DB before/after. | Removing it weakens validation; migration rollback drops only the constraint. |
| `quotations.0118_projectscope_completed_quantity` | Adds non-null quantity defaulting to zero; old ProjectScope rows receive zero. No inference from older work orders. | No FK/uniqueness constraint. | Rollback removes progress quantities entered after activation. SQLite may rebuild the table for this non-null add; PostgreSQL lock/rewrite behavior depends on server version. |
| `quotations.0119_invoicepayment_idempotency_key_and_more` | Adds nullable unique idempotency keys to InvoicePayment and ProjectReceipt. Existing keys initialize null; no backfill. | Unique nullable columns permit multiple nulls in PostgreSQL and SQLite; non-null new keys must be unique. | Rollback drops idempotency keys, not payment/receipt rows. |
| `quotations.0120_invoicepayment_source_receipt_and_more` | Adds nullable links from InvoicePayment to ProjectReceipt or WorkSchedule. Existing allocations remain with both sources null; no fabricated backfill. | FKs use `PROTECT`; partial unique constraints allow only one allocation per non-null source. Check constraint requires at least one source to be null, so both null (legacy), schedule-only, or receipt-only are valid, while both set is rejected. | Rollback drops links/constraints but keeps payment rows. New source relationships will be lost. |
| `quotations.0121_measurementsurface_idempotency_key` | Adds nullable unique key; old surfaces remain null. | Unique nullable column, no FK. | Rollback drops keys, not measurement surfaces. |
| `quotations.0122_propertyroom_idempotency_key` | Adds nullable unique key; old rooms remain null. | Unique nullable column, no FK. | Rollback drops keys, not rooms. |
| `quotations.0123_project_scope_source_references` | Adds nullable ProjectScope links to QuotationItem or WorkChangeItem. Existing scopes stay unlinked; no historical scope backfill. | FKs use `PROTECT`; partial unique constraints prevent linking one source to multiple ProjectScopes; check rejects both source columns set. DB constraints do not enforce that a source belongs to the same quotation, so application validation remains important. | Rollback drops the stable source links and constraints but keeps scopes and progress values. Do not reverse after new links/progress are in use. |

### Dependency order and intended activation

The inspected plan is linear within apps, with `quotations.0120` depending on `jobs.0033`:

```text
jobs.0030 → 0031 → 0032 → 0033 → 0034 → 0035
                       └──────────→ quotations.0120
quotations.0118 → 0119 → 0120 → 0121 → 0122 → 0123
outsourcing.0003 → 0004 → 0005
```

The actual `migrate --plan` order in this workspace is jobs first, outsourcing second, quotations third. The cross-app dependency from quotations 0120 to jobs 0033 is satisfied by that order. Django will also honor the graph if a different target has additional dependencies. Do not use `--fake`.

## Historical subcontract scopes requiring manual reconciliation

Read-only query: `project_scope_id IS NULL AND source_quotation_item_id IS NULL`. It returned **12** scope rows. For every row below both exact source columns are null. The referenced quotations currently have **zero ProjectScope rows**, so there is no ProjectScope ID to reuse. The quotations have no WorkChange records. All 12 work-order scopes have no worker assignments. Candidate quotation lines below are evidence for a human review only; they are not proposed links.

| Scope ID | Work order ID / reference / status | Project and quotation | Scope snapshot | Available evidence (not a source match) |
|---:|---|---|---|---|
| 1 | 2 / `WO/2026-27/00002` / SENT | `BRQ-20261007-0001`, quotation 105 DRAFT | Repair a broken tap; Plumbing; 2 Nos | Quotation item 268 says “Repair a broken tap”, 2 Nos; no exact FK; no work-order quote line or completion. Similar title/quantity do not prove linkage. |
| 2 | 3 / `WO/2026-27/00003` / COMPLETED | `BRQ-20261007-0001`, quotation 105 DRAFT | Interior painting; 729 Sq ft | Candidate quotation item IDs 263 (729), 264 (103), 265 (240), 266 (30), all interior-painting service lines. Completion submissions 2 and 3 exist; submission 3 is current and says “everything done”, but neither submission has a per-scope breakdown in the current schema. |
| 3 | 3 / `WO/2026-27/00003` / COMPLETED | Same project/quotation 105 | Interior painting; 103 Sq ft | Same candidate quotation items 263–266 and generic completion submissions 2/3; no stable per-scope reference. |
| 4 | 3 / `WO/2026-27/00003` / COMPLETED | Same project/quotation 105 | Interior painting; 240 Sq ft | Same candidate quotation items 263–266 and generic completion submissions 2/3; no stable per-scope reference. |
| 5 | 3 / `WO/2026-27/00003` / COMPLETED | Same project/quotation 105 | Interior painting; 30 Sq ft | Same candidate quotation items 263–266 and generic completion submissions 2/3; no stable per-scope reference. |
| 6 | 4 / `WO/2026-27/00004` / WITHDRAWN | `BRQ-20261007-0001`, quotation 105 DRAFT | Premium Painting; 808.15 Sq ft | Candidate quotation item 262 is Premium Painting, 808.15 Sq ft; no exact FK. No work-order quote line or completion. |
| 7 | 5 / `WO/2026-27/00005` / SENT | `BRQ-20261007-0001`, quotation 105 DRAFT | Premium Painting; 808.15 Sq ft | Candidate item 262 is Premium Painting, 808.15 Sq ft. Subcontract quote lines 2 (Premium Painting, 808.15) and 3 (exterior, 1) both have `source_scope_id=NULL`; they do not prove which parent scope they price. |
| 8 | 6 / `WO/2026-27/00006` / SENT | `BRQ-20261008-0001`, quotation 107 CONVERTED | sdf; 2,000 Sq ft | Candidate quotation item 269 is “sdf”, 2,000 Sq ft; no exact FK. No quote line, assignment, or completion. |
| 9 | 6 / `WO/2026-27/00006` / SENT | Same project/quotation 107 | premium paint; 492 Sq ft | Candidate quotation item 270 is “premium paint”, 492 Sq ft; no exact FK. No quote line, assignment, or completion. |
| 10 | 6 / `WO/2026-27/00006` / SENT | Same project/quotation 107 | qwsdsx; 42 Sq ft | Candidate quotation item 272 is “qwsdsx”, 42 Sq ft; no exact FK. No quote line, assignment, or completion. |
| 17 | 9 / `WO/2026-27/00009` / WITHDRAWN | `BRQ-20261007-0001`, quotation 105 DRAFT | Repair a broken tap; Plumbing; 2 Nos | Same candidate item 268 as scope 1; no exact FK. Different work order and withdrawn status; no quote line or completion. |
| 18 | 10 / `WO/2026-27/00010` / WITHDRAWN | `BRQ-20261009-0001`, quotation 108 DRAFT | sdfdsdc; painting; 560 Sq ft | Quotation items 274 (full house cleaning, 1 Nos) and 275 (edfv, 2,534 Sq ft) are present but do not provide an exact source for this scope. No quote line, assignment, or completion. |

Shared context: customer ID 47 and property ID 47 appear on these local rows; main contractor ID 26; receiving contractor IDs 44/49. The work-order scope snapshots contain title/category/quantity/unit and mostly empty `{}` specifications. Quotation 105 is DRAFT despite work order 3 being COMPLETED with a prior accepted timestamp; quotation 107 is CONVERTED; quotation 108 is DRAFT. This status/history inconsistency further prevents treating a label or matching quantity as proof of accepted effective scope. The work-order and quote records, completion summaries, quotation lines, measurement references, and any source documents should be reviewed by the authorized contractors; this report makes no link recommendations.

## Customer payment allocation check

The read-only `manage.py payment_reconciliation_report` returned **11 `LEGACY_MATCH` allocations**: eight WorkSchedule advances and three ProjectReceipts. Each source has exactly one InvoicePayment allocation for exactly the same amount. There are no missing allocations, multiple allocations, or amount mismatches. Existing rows are still note-matched, not backfilled with source FKs. **No fabricated backfill is needed or recommended.** The new nullable source columns allow these legacy rows to remain unchanged.

## Attendance-to-earnings compatibility finding

The inspected local SQLite DB has 24 attendance rows and 15 ledger rows (14 BONUS and one EARNING). The one EARNING row, ID 15, is membership 8, date `2026-10-05`, amount 1,800, note `QA earning`, blank reference. It overlaps attendance row 21 (PRESENT) for the same membership/date. Before 0032 the schema has no `source_attendance`; therefore there is no durable link proving whether that EARNING row is the wage for attendance 21. Its amount also differs from the current monthly formula output. The schema migration will not duplicate it, but the current application path may create an additional attendance EARNING because it finds no source-linked posting. Do not auto-link, delete, or offset it. Resolve with a code-side duplicate guard or explicit authorized accounting review before enabling attendance earnings on this DB; perform an equivalent read-only audit on PostgreSQL staging/production because counts will differ.

## Application/schema compatibility

**Yes. Current application code requires columns and tables that are absent from the current development database.** Among them:

- hiring source columns and attendance approval/source columns (`jobs.0031–0032`);
- reschedule history, earnings adjustment FK and decision history (`jobs.0033–0035`);
- assignment timestamps and completion approval/per-scope progress (`outsourcing.0003–0005`);
- scope progress, payment idempotency/source links, room/surface idempotency keys and ProjectScope source references (`quotations.0118–0123`).

Serving the current Phase 2 application code against this pre-migration DB can fail when those models/endpoints query or write. Activate the schema before starting the new code. An older code release can generally read an expanded schema, but confirm old clients tolerate newly written status values and exercise rollback against staging first. Do not roll back once new history, audit, source-link, completion or progress rows have been written; forward-fix is preferred.

## Backup and restore runbooks

### Workspace SQLite database

Current database path: `backend/db.sqlite3`. Stop the local Django server and any process with this DB open before activation or restore. Use SQLite's backup API (rather than copying a live DB file) and verify both the backup and checksum:

```powershell
Set-Location 'D:\projects\Bharath Painters Application'
$source = (Resolve-Path '.\backend\db.sqlite3').Path
$stamp = Get-Date -Format 'yyyyMMdd-HHmmss'
$backupDir = Join-Path (Get-Location) 'backend\.qa-temp'
New-Item -ItemType Directory -Force $backupDir | Out-Null
$backup = Join-Path $backupDir "pre-phase2-activation-$stamp.sqlite3"
@'
import sqlite3, sys
from pathlib import Path
src = sqlite3.connect(Path(sys.argv[1]).resolve().as_uri() + '?mode=ro', uri=True)
dst = sqlite3.connect(sys.argv[2])
src.backup(dst)
print('backup_integrity:', dst.execute('PRAGMA integrity_check').fetchone()[0])
dst.close(); src.close()
'@ | backend\.qa-venv\Scripts\python.exe - $source $backup
Get-FileHash -Algorithm SHA256 $backup
```

Keep the returned backup path and SHA-256 outside the repository and verify `backup_integrity: ok`. For restore, stop all writers, choose and verify the intended backup, preserve the current DB under a separate timestamped name, then copy pages from the backup into `backend/db.sqlite3` using SQLite's backup API. Require `PRAGMA integrity_check` to return `ok` before restarting Django:

```powershell
# Run only after stopping Django and all other writers.
$restoreBackup = (Resolve-Path $backup).Path
$target = (Resolve-Path '.\backend\db.sqlite3').Path
$stamp = Get-Date -Format 'yyyyMMdd-HHmmss'
Copy-Item $target "$target.pre-restore-$stamp"
@'
import sqlite3, sys
from pathlib import Path
src = sqlite3.connect(Path(sys.argv[1]).resolve().as_uri() + '?mode=ro', uri=True)
dst = sqlite3.connect(sys.argv[2])
src.backup(dst)
print('restored_integrity:', dst.execute('PRAGMA integrity_check').fetchone()[0])
dst.close(); src.close()
'@ | backend\.qa-venv\Scripts\python.exe - $restoreBackup $target
```

Do not restore by copying a backup over a DB while Django is running. Restoring the whole DB discards every write made after the backup; record the recovery point and accepted data-loss window first.

### PostgreSQL deployment

This workspace does not expose the deployment's host/database/version or credentials. First identify the intended service and obtain its private connection settings from the deployment secret manager. Install PostgreSQL client tools (`pg_dump`, `pg_restore`, `psql`) compatible with the server major version. Prefer a protected `PGSERVICEFILE` plus `PGPASSFILE` over typing a password into shell history; never print `DATABASE_URL`.

After configuring a service entry named `bharath-phase2-prod` and a protected password file, the commands are:

```powershell
$env:PGSERVICEFILE = "$env:APPDATA\postgresql\.pg_service.conf"
$env:PGPASSFILE = "$env:APPDATA\postgresql\pgpass.conf"
$service = 'bharath-phase2-prod'
$stamp = Get-Date -Format 'yyyyMMdd-HHmmss'
$dump = Join-Path (Get-Location) "pre-phase2-activation-$stamp.dump"
psql --dbname="service=$service" --set=ON_ERROR_STOP=1 --tuples-only --command "SELECT current_database(), current_user, version();"
pg_dump --dbname="service=$service" --format=custom --no-owner --no-acl --file=$dump
pg_restore --list $dump | Out-File "$dump.toc" -Encoding utf8
Get-FileHash -Algorithm SHA256 $dump
```

Before production, restore the dump into a separate, empty PostgreSQL staging database/service and verify application checks plus the migration run there. Restore rehearsal command for that disposable target:

```powershell
$restoreService = 'bharath-phase2-restore-test' # provisioned empty staging DB, never production
pg_restore --dbname="service=$restoreService" --no-owner --no-acl --exit-on-error $dump
psql --dbname="service=$restoreService" --set=ON_ERROR_STOP=1 --command "SELECT current_database(), version();"
```

For a real incident, prefer the provider's point-in-time recovery into a separate database and validate it before redirecting traffic. A full overwrite/`--clean` restore is destructive and is not included as a production command; it needs a separately approved incident runbook and a defined data-loss window.

## Activation commands — not run

After the three NO-GO gates above are cleared, backup and restore rehearsal succeed, and the environment is explicitly approved, use this sequence against the intended DB. First inspect and save the plan:

```powershell
python manage.py showmigrations jobs outsourcing quotations
python manage.py migrate --plan
```

For the inspected graph, target the current Phase 2 leaves in dependency order:

```powershell
python manage.py migrate jobs 0035 --noinput
python manage.py migrate outsourcing 0005 --noinput
python manage.py migrate quotations 0123 --noinput
python manage.py showmigrations jobs outsourcing quotations
python manage.py check --database default
```

Run these from `backend` using the deployment's configured database service. Confirm each targeted migration is applied and inspect `showmigrations` for unrelated pending migrations before proceeding. If the target's plan differs from this workspace plan, stop and review it; do not apply unrelated migrations accidentally. Do not use `--fake` or reverse migrations as a rollback shortcut.

## Read-only checks performed

- Local migration status and `manage.py migrate --plan`.
- Direct SQLite `PRAGMA integrity_check` and `PRAGMA foreign_key_check`.
- Read-only unlinked subcontract-scope query and supporting joins to project scopes, quotation lines, work changes, subcontract quote lines, assignments and completion summaries.
- `manage.py payment_reconciliation_report` (11 exact amount matches; read-only).
- Attendance/ledger overlap query (24 attendance rows, 15 ledger rows; one ambiguous same-day EARNING overlap).
- No migration, backfill, historical record change, push or deployment was performed.
