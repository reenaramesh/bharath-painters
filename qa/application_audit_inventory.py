"""Application audit inventory and read-only SQLite consistency evidence.

This script imports no application modules, never starts Django, and opens the
stored SQLite database only using URI mode=ro and PRAGMA query_only=ON. Output
contains source metadata and record IDs/counts, never customer names/phones,
tokens, passwords, payment references or other stored free text.
"""
from __future__ import annotations

import ast
import collections
import datetime as dt
import hashlib
import json
import re
import sqlite3
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'output/application-audit'
APPS = ('accounts', 'jobs', 'quotations', 'billing', 'outsourcing', 'call_inbox')
PREFIX = {app: f'/api/{app.replace("_", "-")}/' for app in APPS}
ROLES = ['CONTRACTOR', 'PAINTER', 'CUSTOMER', 'ADMIN', 'SUPPORT', 'PUBLIC']


def rel(path):
    return path.relative_to(ROOT).as_posix()


def source(path):
    return path.read_text(encoding='utf-8-sig')


def expr(node):
    return ast.unparse(node) if node is not None else None


def literal(node, fallback=None):
    try:
        return ast.literal_eval(node)
    except (ValueError, TypeError):
        return fallback


def hashfile(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def assignments(node):
    result = {}
    for child in node.body:
        if isinstance(child, ast.Assign):
            for target in child.targets:
                if isinstance(target, ast.Name):
                    result[target.id] = child.value
    return result


def extract_source():
    files, symbols, trees, classes, models, serializers, services = [], [], {}, {}, [], [], []
    errors = []
    for app in APPS:
        for path in sorted((ROOT / 'backend' / app).rglob('*.py')):
            if any(part in {'__pycache__', 'migrations'} for part in path.parts):
                continue
            text = source(path)
            record = {'path': rel(path), 'sha256': hashfile(path), 'lines': len(text.splitlines()), 'app': app}
            files.append(record)
            try:
                tree = ast.parse(text)
            except SyntaxError as error:
                errors.append({'path': rel(path), 'line': error.lineno, 'error': error.msg})
                continue
            trees[rel(path)] = tree
            module = rel(path)[8:-3].replace('/', '.')
            for node in tree.body:
                if not isinstance(node, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
                    continue
                row = {'name': node.name, 'qualified_name': f'{module}.{node.name}', 'path': rel(path),
                       'line': node.lineno, 'end_line': node.end_lineno, 'kind': 'class' if isinstance(node, ast.ClassDef) else 'function'}
                if isinstance(node, ast.ClassDef):
                    row['bases'] = [expr(n) for n in node.bases]
                    row['methods'] = [{'name': x.name, 'line': x.lineno, 'end_line': x.end_lineno}
                                      for x in node.body if isinstance(x, (ast.FunctionDef, ast.AsyncFunctionDef))]
                    row['attributes'] = {k: expr(v) for k, v in assignments(node).items()
                                         if k in {'permission_classes', 'authentication_classes', 'serializer_class', 'http_method_names'}}
                    classes[row['qualified_name']] = (node, row)
                symbols.append(row)
                if ('service' in path.stem or path.stem in {'workflow', 'project_scope_sync', 'draft_serializers', 'allocations', 'sharing', 'pricing', 'attendance_earnings', 'hiring_outcomes'}) and not path.stem.startswith('test'):
                    services.append(row.copy())
                if path.name == 'models.py' and isinstance(node, ast.ClassDef) and node.name != 'BharathUserManager':
                    attrs = assignments(node)
                    fields = []
                    for name, value in attrs.items():
                        if isinstance(value, ast.Call) and expr(value.func).startswith('models.'):
                            fields.append({'name': name, 'type': expr(value.func).split('.')[-1], 'line': value.lineno,
                                           'target': expr(value.args[0]) if value.args else None,
                                           'options': {kw.arg: expr(kw.value) for kw in value.keywords if kw.arg in {'null', 'blank', 'unique', 'related_name', 'on_delete', 'db_column', 'max_digits', 'decimal_places'}}})
                    meta = next((x for x in node.body if isinstance(x, ast.ClassDef) and x.name == 'Meta'), None)
                    ma = assignments(meta) if meta else {}
                    abstract = literal(ma.get('abstract'), False)
                    table = literal(ma.get('db_table'), f'{app}_{node.name.lower()}')
                    models.append({**row, 'app': app, 'abstract': abstract, 'table': table, 'fields': fields,
                                   'constraints': expr(ma.get('constraints')), 'unique_together': expr(ma.get('unique_together'))})
                if 'serializers' in path.stem and isinstance(node, ast.ClassDef):
                    meta = next((x for x in node.body if isinstance(x, ast.ClassDef) and x.name == 'Meta'), None)
                    ma = assignments(meta) if meta else {}
                    serializers.append({**row, 'model': expr(ma.get('model')), 'fields': expr(ma.get('fields')),
                                        'read_only_fields': expr(ma.get('read_only_fields'))})
    return {'files': files, 'symbols': symbols, 'trees': trees, 'classes': classes, 'models': models,
            'serializers': serializers, 'services': services, 'errors': errors}


GENERIC = {
    'ListAPIView': ['GET'], 'CreateAPIView': ['POST'], 'ListCreateAPIView': ['GET', 'POST'],
    'RetrieveAPIView': ['GET'], 'UpdateAPIView': ['PUT', 'PATCH'], 'DestroyAPIView': ['DELETE'],
    'RetrieveUpdateAPIView': ['GET', 'PUT', 'PATCH'], 'RetrieveDestroyAPIView': ['GET', 'DELETE'],
    'RetrieveUpdateDestroyAPIView': ['GET', 'PUT', 'PATCH', 'DELETE'],
}


def api_routes(data):
    rows = []

    def inherited_methods(qual, seen=None):
        seen = set() if seen is None else seen
        if qual in seen or qual not in data['classes']:
            return []
        seen.add(qual)
        cl, _ = data['classes'][qual]
        methods = [x.name.upper() for x in cl.body if isinstance(x, ast.FunctionDef) and x.name in {'get', 'post', 'put', 'patch', 'delete', 'head', 'options'}]
        module = qual.rsplit('.', 1)[0]
        for base in cl.bases:
            short = expr(base).split('.')[-1]
            methods += GENERIC.get(short, [])
            methods += inherited_methods(f'{module}.{short}', seen)
        allowed = literal(assignments(cl).get('http_method_names'))
        return [m for m in methods if not allowed or m.lower() in allowed]

    for app in APPS:
        path = ROOT / 'backend' / app / 'urls.py'
        tree = data['trees'][rel(path)]
        imports = {}
        for n in tree.body:
            if isinstance(n, ast.ImportFrom):
                module = (app + '.' if n.level else '') + (n.module or '')
                for alias in n.names:
                    imports[alias.asname or alias.name] = f'{module}.{alias.name}'
        for node in ast.walk(tree):
            if not isinstance(node, ast.Call) or expr(node.func) not in {'path', 're_path'} or len(node.args) < 2:
                continue
            pattern, view = literal(node.args[0]), node.args[1]
            raw = expr(view)
            rootname = raw.split('(')[0].split('.')[0]
            qual = imports.get(rootname, rootname)
            resolved = data['classes'].get(qual)
            methods, basis = [], 'explicit view methods'
            evidence = []
            if resolved:
                cl, symbol = resolved
                methods = inherited_methods(qual)
                basis = 'explicit methods plus recursively inspected application bases and DRF generic API views'
                if any(isinstance(arg, ast.Dict) for arg in getattr(view, 'args', [])):
                    for arg in view.args:
                        if isinstance(arg, ast.Dict):
                            methods += [str(k).upper() for k in literal(arg, {})]
                text = source(ROOT / symbol['path']).splitlines()
                evidence = [{'line': i + 1, 'text': text[i].strip()} for i in range(cl.lineno - 1, cl.end_lineno)
                            if any(x in text[i] for x in ['permission_classes', 'authentication_classes', '.role ', '.Roles.', 'select_for_update', 'serializer_class'])]
                location = {'path': symbol['path'], 'line': symbol['line'], 'end_line': symbol['end_line']}
            else:
                location = None
                if rootname == 'TokenRefreshView':
                    methods, basis = ['POST'], 'rest_framework_simplejwt TokenRefreshView external'
                elif rootname == 'action_view':
                    methods, basis = ['POST'], 'call_inbox.views.action_view factory'
                elif rootname == 'profile_image':
                    methods, basis = ['GET'], 'Django function view; GET semantics'
                else:
                    basis = 'unresolved; inspect source'
            if not methods and resolved:
                basis = 'inherited application base; inspect source'
            rows.append({'app': app, 'route': PREFIX[app] + pattern, 'pattern': pattern, 'view': qual,
                         'view_expression': raw, 'name': next((literal(k.value) for k in node.keywords if k.arg == 'name'), None),
                         'methods': sorted(set(methods)), 'method_basis': basis, 'url_source': rel(path),
                         'url_line': node.lineno, 'view_source': location, 'authority_evidence': evidence})
    return rows


def navigation():
    text = source(ROOT / 'frontend/src/config/navigation.js')
    aliases = {'C': ['CONTRACTOR'], 'E': ['PAINTER'], 'A': ['ADMIN'], 'U': ['CUSTOMER'], 'S': ['SUPPORT'], 'all': ROLES[:-1], 'workers': ['CONTRACTOR', 'PAINTER']}
    result = []
    for number, line in enumerate(text.splitlines(), 1):
        match = re.search(r'item\("([^"]+)",\s*"([^"]+)",\s*"([^"]+)",\s*\w+,\s*"([^"]+)",\s*(\[[^\]]+\]|\w+)', line)
        if not match:
            continue
        id_, label, route, group, role_expr = match.groups()
        roles = aliases.get(role_expr, [])
        if role_expr.startswith('['):
            roles = [r for key in re.findall(r'\b[C E A U S]\b', role_expr) for r in aliases.get(key, [])]
        result.append({'id': id_, 'label': label, 'route': route, 'group': group, 'roles': roles,
                       'verified': 'verified: true' in line, 'employment': next(iter(re.findall(r'employment: "([^"]+)"', line)), None),
                       'line': number, 'source': 'frontend/src/config/navigation.js',
                       'aliases': re.findall(r'"(/[^\"]*)"', line)[1:]})
    return result


def frontend_routes(nav):
    text = source(ROOT / 'frontend/src/App.jsx')
    matches = list(re.finditer(r'<Route\b', text))
    rows = []
    for i, start in enumerate(matches):
        end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        block = text[start.start():end]
        pattern = re.search(r'\bpath="([^"]+)"', block)
        if not pattern:
            continue
        pattern = pattern.group(1)
        names = re.findall(r'<([A-Z]\w*)\b', block)
        guards = [n for n in names if n.endswith('Route') or n == 'Navigate']
        component = next((n for n in names if n not in {'Route', 'Routes', 'Navigate', 'Suspense'} and not n.endswith('Route')), None)
        redirect = re.search(r'<Navigate\s+to="([^"]+)"', block)
        entries = [n for n in nav if n['route'].split('?')[0] == pattern or pattern in n['aliases']]
        pagepath = ROOT / f'frontend/src/pages/{component}.jsx' if component else None
        rows.append({'route': pattern, 'page': component, 'page_source': rel(pagepath) if pagepath and pagepath.exists() else None,
                     'redirect_to': redirect.group(1) if redirect else None, 'guards': guards,
                     'authenticated_shell': start.start() > text.find('<ProtectedRoute>') and not pattern.startswith('/preview'),
                     'navigation_roles': sorted({r for n in entries for r in n['roles']}),
                     'line': text.count('\n', 0, start.start()) + 1, 'source': 'frontend/src/App.jsx',
                     'development_only': pattern.startswith('/preview/')})
    return rows


def client_sources(root):
    rows = []
    for path in sorted(root.rglob('*')):
        if path.suffix not in {'.js', '.jsx', '.ts', '.tsx'}:
            continue
        if any(x in {'node_modules', 'dist', '.expo'} for x in path.parts):
            continue
        text = source(path)
        routes = [{'path_expression': m.group(2), 'line': text.count('\n', 0, m.start()) + 1}
                  for m in re.finditer(r'([\'"`])(/(?:accounts|quotations|jobs|billing|outsourcing|call-inbox)/[^\'"`\n]*)\1', text)]
        imports = [{'module': m.group(1), 'line': text.count('\n', 0, m.start()) + 1}
                   for m in re.finditer(r'\bfrom\s+[\'"]([^\'"]+)[\'"]', text)]
        exports = [{'name': m.group(1), 'line': text.count('\n', 0, m.start()) + 1}
                   for m in re.finditer(r'export\s+(?:default\s+)?(?:async\s+)?(?:function|class|const|type|interface)\s+(\w+)', text)]
        rows.append({'path': rel(path), 'lines': len(text.splitlines()), 'sha256': hashfile(path),
                     'api_call_sites': routes, 'imports': imports, 'exports': exports})
    return rows


def db_audit(models):
    path = ROOT / 'backend/db.sqlite3'
    before = hashfile(path)
    con = sqlite3.connect(path.resolve().as_uri() + '?mode=ro', uri=True)
    con.row_factory = sqlite3.Row
    con.execute('PRAGMA query_only=ON')
    result = {'database': 'backend/db.sqlite3', 'connection_mode': 'URI mode=ro; PRAGMA query_only=ON',
              'sha256_before': before, 'pii_policy': 'counts, schema and integer IDs only; no stored free text',
              'tables': {}, 'checks': [], 'schema_gaps': [], 'migration_gaps': []}
    tables = [r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'")]
    for name in sorted(tables):
        if not any(name.startswith(app + '_') for app in APPS):
            continue
        columns = [dict(r) for r in con.execute(f'PRAGMA table_info("{name}")')]
        fks = [dict(r) for r in con.execute(f'PRAGMA foreign_key_list("{name}")')]
        indexes = [dict(r) for r in con.execute(f'PRAGMA index_list("{name}")')]
        result['tables'][name] = {'rows': con.execute(f'SELECT COUNT(*) FROM "{name}"').fetchone()[0],
                                  'columns': columns, 'foreign_keys': fks, 'indexes': indexes}

    def check(name, sql, detail='SQL result rows are candidates or explicit invariant violations; never auto-reconcile.', requires=None):
        if requires:
            for table, cols in requires.items():
                existing = {c['name'] for c in result['tables'].get(table, {}).get('columns', [])}
                if not set(cols) <= existing:
                    result['checks'].append({'check': name, 'status': 'SKIPPED_SCHEMA_GAP', 'requires': requires, 'detail': detail})
                    return
        try:
            rows = [dict(r) for r in con.execute(sql)]
            result['checks'].append({'check': name, 'status': 'CHECKED', 'query': sql, 'result_count': len(rows), 'rows': rows, 'detail': detail})
        except sqlite3.DatabaseError as error:
            result['checks'].append({'check': name, 'status': 'QUERY_ERROR', 'error': str(error), 'query': sql})

    # Every declared database FK, independently of current Django schema.
    orphan_rows = []
    for table, meta in result['tables'].items():
        for fk in meta['foreign_keys']:
            sql = f'SELECT a.id AS row_id FROM "{table}" a LEFT JOIN "{fk["table"]}" b ON a."{fk["from"]}"=b."{fk["to"]}" WHERE a."{fk["from"]}" IS NOT NULL AND b."{fk["to"]}" IS NULL'
            ids = [r[0] for r in con.execute(sql)]
            if ids:
                orphan_rows.append({'table': table, 'column': fk['from'], 'target_table': fk['table'], 'row_ids': ids})
    result['foreign_key_orphans'] = orphan_rows
    result['foreign_key_check_count'] = len(list(con.execute('PRAGMA foreign_key_check')))
    result['quick_check'] = [r[0] for r in con.execute('PRAGMA quick_check')]

    duplicate_keys = [
        ('customer_contractor_connection', 'quotations_contractorcustomerconnection', ['customer_id', 'contractor_id'], ''),
        ('saved_customer_contacts', 'quotations_savedcustomercontact', ['customer_id', 'contractor_id'], ''),
        ('customer_normalized_mobile', 'quotations_customer', ['normalized_mobile'], ''),
        ('customer_portal_link', 'quotations_customer', ['portal_user_id'], 'portal_user_id IS NOT NULL'),
        ('property_customer_contact', 'quotations_propertycontact', ['property_id', 'customer_id'], ''),
        ('active_primary_property_contact', 'quotations_propertycontact', ['property_id'], "is_primary=1 AND status='ACTIVE'"),
        ('team_membership', 'jobs_contractorapplicatorteam', ['contractor_id', 'painter_id'], ''),
        ('attendance_membership_day', 'jobs_applicatorattendance', ['membership_id', 'date'], ''),
        ('schedule_painter_assignment', 'jobs_workschedulepainter', ['schedule_id', 'painter_id'], ''),
        ('job_application', 'jobs_jobapplication', ['job_id', 'painter_id'], ''),
        ('workorder_employee_assignment', 'outsourcing_workorderassignment', ['work_order_id', 'employee_id'], ''),
        ('subcontract_invoice_per_order', 'outsourcing_subcontractinvoice', ['work_order_id'], ''),
        ('current_subcontract_quote', 'outsourcing_subcontractquote', ['work_order_id'], 'is_current=1'),
        ('current_completion', 'outsourcing_workordercompletion', ['work_order_id'], 'is_current=1'),
    ]
    for label, table, cols, where in duplicate_keys:
        # grouping by dates/phone is safe internally; only IDs and counts are emitted.
        check('duplicate_' + label, f'SELECT COUNT(*) AS occurrences,GROUP_CONCAT(id) AS row_ids FROM "{table}"' +
              (' WHERE ' + where if where else '') + ' GROUP BY ' + ','.join(cols) + ' HAVING COUNT(*)>1',
              'Exact business-key collision. Inspect ownership/state before any change; no PII grouping values emitted.')
    checks = [
        ('possible_repeated_earning', "SELECT COUNT(*) AS occurrences,GROUP_CONCAT(id) AS row_ids FROM jobs_applicatorledgerentry WHERE entry_type='EARNING' GROUP BY membership_id,date,amount,COALESCE(schedule_id,-1) HAVING COUNT(*)>1", 'Matching member/date/amount/schedule earnings require evidence; not automatically duplicates.'),
        ('possible_repeated_invoice_payment', "SELECT COUNT(*) AS occurrences,GROUP_CONCAT(id) AS row_ids FROM quotations_invoicepayment GROUP BY invoice_id,received_date,amount,payment_mode,payment_reference HAVING COUNT(*)>1", 'Matching payment signatures may be legitimate split receipts; unconfirmed.'),
        ('invoice_cached_paid_mismatch', 'SELECT i.id AS invoice_id,i.amount_paid AS cached_paid,COALESCE(SUM(p.amount),0) AS payment_sum FROM quotations_invoice i LEFT JOIN quotations_invoicepayment p ON p.invoice_id=i.id GROUP BY i.id HAVING ABS(i.amount_paid-COALESCE(SUM(p.amount),0))>0.005', 'Invoice cache versus stored payments; financial mismatch.'),
        ('invoice_overpaid_or_negative', 'SELECT id AS invoice_id FROM quotations_invoice WHERE grand_total<0 OR amount_paid<0 OR amount_paid>grand_total+0.005', 'Nonnegative bounded invoice financial totals.'),
        ('invoice_status_amount_conflict', "SELECT id AS invoice_id,status FROM quotations_invoice WHERE status!='CANCELLED' AND ((status='PAID' AND amount_paid<grand_total-0.005) OR (status='PART_PAID' AND (amount_paid<=0 OR amount_paid>=grand_total)) OR (status='ISSUED' AND amount_paid>0))", 'Status/paid amount invariant; zero-total invoices require policy review.'),
        ('nonpositive_invoice_payments', 'SELECT id AS payment_id FROM quotations_invoicepayment WHERE amount<=0', 'Payment must be positive.'),
        ('subcontract_invoice_cached_paid_mismatch', 'SELECT i.id AS invoice_id,i.amount_paid AS cached_paid,COALESCE(SUM(p.amount),0) AS payment_sum FROM outsourcing_subcontractinvoice i LEFT JOIN outsourcing_subcontractinvoicepayment p ON p.invoice_id=i.id GROUP BY i.id HAVING ABS(i.amount_paid-COALESCE(SUM(p.amount),0))>0.005', 'Separate subcontract ledger cache versus payments.'),
        ('subcontract_invoice_balance_mismatch', 'SELECT id AS invoice_id FROM outsourcing_subcontractinvoice WHERE ABS(balance-(total-amount_paid))>0.005 OR total<0 OR amount_paid<0 OR amount_paid>total+0.005', 'Subcontract total/paid/balance invariant.'),
        ('property_connection_owner_mismatch', 'SELECT p.id AS property_id,p.connection_id FROM quotations_property p JOIN quotations_contractorcustomerconnection c ON c.id=p.connection_id WHERE p.contractor_id IS NOT NULL AND p.contractor_id!=c.contractor_id', 'Stored property owner versus connection contractor.'),
        ('quotation_connection_owner_mismatch', 'SELECT q.id AS quotation_id,q.connection_id FROM quotations_quotation q JOIN quotations_contractorcustomerconnection c ON c.id=q.connection_id WHERE q.contractor_id!=c.contractor_id OR q.customer_id!=c.customer_id', 'Quotation contractor/customer must agree with scoped relationship.'),
        ('measurement_connection_owner_mismatch', 'SELECT m.id AS measurement_id FROM quotations_propertymeasurement m JOIN quotations_contractorcustomerconnection c ON c.id=m.connection_id WHERE m.contractor_id!=c.contractor_id', 'Measurement contractor versus scoped relationship.'),
        ('cross_owner_invoice_quotation', 'SELECT i.id AS invoice_id FROM quotations_invoice i JOIN quotations_quotation q ON q.id=i.quotation_id WHERE i.contractor_id!=q.contractor_id', 'Invoice and quotation owner must agree.'),
        ('cross_owner_receipt_quotation', 'SELECT r.id AS receipt_id FROM quotations_projectreceipt r JOIN quotations_quotation q ON q.id=r.quotation_id WHERE r.contractor_id!=q.contractor_id', 'Receipt and quotation owner must agree.'),
        ('self_subcontract', 'SELECT id AS work_order_id FROM outsourcing_subcontractworkorder WHERE main_contractor_id=receiving_contractor_id', 'Main and receiving contractor must differ.'),
        ('subcontract_quotation_owner_mismatch', 'SELECT w.id AS work_order_id FROM outsourcing_subcontractworkorder w JOIN quotations_quotation q ON q.id=w.quotation_id WHERE w.main_contractor_id!=q.contractor_id', 'Work-order issuer must own quotation.'),
        ('attendance_schedule_owner_mismatch', 'SELECT a.id AS attendance_id FROM jobs_applicatorattendance a JOIN jobs_contractorapplicatorteam t ON t.id=a.membership_id JOIN jobs_workschedule s ON s.id=a.schedule_id JOIN quotations_quotation q ON q.id=s.quotation_id WHERE t.contractor_id!=q.contractor_id', 'Attendance schedule belongs to same employer.'),
        ('ledger_schedule_owner_mismatch', 'SELECT l.id AS ledger_id FROM jobs_applicatorledgerentry l JOIN jobs_contractorapplicatorteam t ON t.id=l.membership_id JOIN jobs_workschedule s ON s.id=l.schedule_id JOIN quotations_quotation q ON q.id=s.quotation_id WHERE t.contractor_id!=q.contractor_id', 'Ledger schedule belongs to same employer.'),
        ('membership_wrong_roles', "SELECT t.id AS membership_id FROM jobs_contractorapplicatorteam t JOIN accounts_bharathuser c ON c.id=t.contractor_id JOIN accounts_bharathuser p ON p.id=t.painter_id WHERE c.role!='CONTRACTOR' OR p.role!='PAINTER'", 'Team actor roles.'),
        ('assignment_wrong_role', "SELECT a.id AS assignment_id FROM jobs_workschedulepainter a JOIN accounts_bharathuser u ON u.id=a.painter_id WHERE u.role!='PAINTER'", 'Assignment employee actor role.'),
        ('confirmed_schedule_missing_acceptances', "SELECT id AS schedule_id,status FROM jobs_workschedule WHERE status IN ('CONFIRMED','IN_PROGRESS','COMPLETED') AND (customer_accepted=0 OR contractor_accepted=0)", 'Historical schedule acceptance invariant; investigate receipt/legacy policy before interpretation.'),
        ('completed_schedule_missing_timestamp', "SELECT id AS schedule_id FROM jobs_workschedule WHERE status='COMPLETED' AND work_completed_at IS NULL", 'Completion lifecycle timestamp.'),
        ('completed_assignment_missing_timestamp', "SELECT id AS assignment_id FROM jobs_workschedulepainter WHERE status='COMPLETED' AND work_completed_at IS NULL", 'Assignment lifecycle timestamp.'),
        ('unlinked_subcontract_scopes', 'SELECT id AS scope_id,work_order_id FROM outsourcing_subcontractworkorderscope WHERE project_scope_id IS NULL AND source_quotation_item_id IS NULL', 'Legacy scope snapshots have no stable source. Preserve all; mapping must be explicit and manually approved.'),
        ('cross_quotation_project_scope_link', 'SELECT s.id AS scope_id FROM outsourcing_subcontractworkorderscope s JOIN outsourcing_subcontractworkorder w ON w.id=s.work_order_id JOIN quotations_projectscope p ON p.id=s.project_scope_id WHERE p.quotation_id!=w.quotation_id', 'Snapshot source must belong to work-order quotation.'),
        ('cross_quotation_item_scope_link', 'SELECT s.id AS scope_id FROM outsourcing_subcontractworkorderscope s JOIN outsourcing_subcontractworkorder w ON w.id=s.work_order_id JOIN quotations_quotationitem i ON i.id=s.source_quotation_item_id WHERE i.quotation_id!=w.quotation_id', 'Snapshot quotation item must belong to work-order quotation.'),
    ]
    for name, query, detail in checks:
        check(name, query, detail)
    for name, table, columns, group in [
        ('invoice_schedule_source_duplicates', 'quotations_invoicepayment', ['source_schedule_id'], 'source_schedule_id'),
        ('invoice_receipt_source_duplicates', 'quotations_invoicepayment', ['source_receipt_id'], 'source_receipt_id'),
        ('attendance_earning_source_duplicates', 'jobs_applicatorledgerentry', ['source_attendance_id'], 'source_attendance_id'),
        ('schedule_job_application_source_duplicates', 'jobs_workschedulepainter', ['source_application_id'], 'source_application_id'),
        ('schedule_booking_source_duplicates', 'jobs_workschedulepainter', ['source_booking_id'], 'source_booking_id'),
        ('project_scope_quotation_source_duplicates', 'quotations_projectscope', ['source_quotation_item_id'], 'source_quotation_item_id'),
    ]:
        check(name, f'SELECT COUNT(*) AS occurrences,GROUP_CONCAT(id) AS row_ids FROM {table} WHERE {group} IS NOT NULL GROUP BY {group} HAVING COUNT(*)>1', requires={table: columns})

    # Reproduce the existing reconciliation command's matching rule without ORM.
    # Notes are read only in memory; never emitted. A legacy text match is not a
    # safe mapping proposal and must not be used to write source links.
    columns = {c['name'] for c in result['tables']['quotations_invoicepayment']['columns']}
    links = {'source_schedule_id', 'source_receipt_id'} <= columns
    allocation_rows = []
    sources = []
    for r in con.execute("SELECT s.id,s.quotation_id,s.advance_amount AS amount,i.id AS invoice_id FROM jobs_workschedule s JOIN quotations_invoice i ON i.quotation_id=s.quotation_id WHERE s.payment_status='CONFIRMED' AND s.advance_amount>0"):
        sources.append(('schedule_advance', dict(r), f'Advance payment (schedule #{r["id"]})'))
    for r in con.execute('SELECT r.id,r.quotation_id,r.amount,r.receipt_number,i.id AS invoice_id FROM quotations_projectreceipt r JOIN quotations_invoice i ON i.quotation_id=r.quotation_id'):
        sources.append(('quotation_receipt', dict(r), f'Quotation receipt ({r["receipt_number"]})'))
    for typ, r, note in sources:
        linked = []
        if links:
            column = 'source_schedule_id' if typ == 'schedule_advance' else 'source_receipt_id'
            linked = list(con.execute(f'SELECT id,amount FROM quotations_invoicepayment WHERE {column}=?', (r['id'],)))
        match = linked or list(con.execute('SELECT id,amount FROM quotations_invoicepayment WHERE invoice_id=? AND ' +
                                          ('notes LIKE ?' if typ == 'schedule_advance' else 'notes=?'),
                                          (r['invoice_id'], note + '%' if typ == 'schedule_advance' else note)))
        expected = Decimal(str(r['amount']))
        allocated = sum((Decimal(str(x['amount'])) for x in match), Decimal('0'))
        state = 'MISSING' if not match else 'MULTIPLE' if len(match) > 1 else 'AMOUNT_MISMATCH' if expected != allocated else 'ALLOCATED' if linked else 'LEGACY_MATCH'
        allocation_rows.append({'source_type': typ, 'source_id': r['id'], 'quotation_id': r['quotation_id'], 'invoice_id': r['invoice_id'],
                                'expected_amount': str(expected), 'allocated_amount': str(allocated), 'payment_ids': [x['id'] for x in match], 'status': state})
    result['payment_allocation_reconciliation'] = {'source_link_columns_present': links,
        'summary': dict(collections.Counter(r['status'] for r in allocation_rows)), 'sources': allocation_rows,
        'rule_source': 'backend/quotations/management/commands/payment_reconciliation_report.py',
        'warning': 'Legacy text signatures validate historical amounts only; they do not prove identity. No mapping inferred or written.'}

    for model in models:
        if model['abstract']:
            continue
        table = model['table']
        if table not in result['tables']:
            result['schema_gaps'].append({'model': model['qualified_name'], 'missing_table': table})
            continue
        dbcolumns = {c['name'] for c in result['tables'][table]['columns']}
        missing = []
        for field in model['fields']:
            if field['type'] == 'ManyToManyField':
                continue
            column = field['name'] + ('_id' if field['type'] in {'ForeignKey', 'OneToOneField'} else '')
            if column not in dbcolumns:
                missing.append(column)
        if missing:
            result['schema_gaps'].append({'model': model['qualified_name'], 'table': table, 'missing_columns': missing})
    applied = {(r[0], r[1]) for r in con.execute('SELECT app,name FROM django_migrations')}
    for app in APPS:
        files = sorted((ROOT / 'backend' / app / 'migrations').glob('[0-9]*.py'))
        pending = [p.stem for p in files if (app, p.stem) not in applied]
        if pending:
            result['migration_gaps'].append({'app': app, 'source_migrations_absent_from_history': pending})
    con.close()
    result['sha256_after'] = hashfile(path)
    result['database_file_unchanged'] = before == result['sha256_after']
    return result


def duplicate_candidates():
    def group(id_, classification, title, evidence, callers, recommendation, confirmed=True):
        return {'id': id_, 'classification': classification, 'title': title, 'confirmed': confirmed,
                'evidence': evidence, 'callers': callers, 'canonical_recommendation': recommendation}
    groups = [
        group('attendance-effect', 'A', 'Identical attendance-tab effect repeated adjacently',
              ['mobile/src/screens/PainterWorkspaceScreen.tsx:73-74 (baseline; line locations can shift during authorized fixes)'],
              ['mobile/app/role.tsx: PainterWorkspaceScreen'], 'Keep one ATTENDANCE synchronization effect; mobile audit owner handles the bounded fix.'),
        group('lead-opportunity', 'C', 'Leads and Opportunities share the same Lead entity and endpoints',
              ['frontend/src/pages/Leads.jsx', 'frontend/src/pages/Opportunities.jsx', 'frontend/src/pages/OpportunityDetail.jsx', 'backend/quotations/models.py:681 Lead', 'backend/quotations/urls.py leads/'],
              ['/leads', '/opportunities', '/opportunities/new', '/opportunities/:id', 'mobile customers/leads module'],
              'Canonical data lifecycle remains Lead; share query/status/form helpers when concrete drift is demonstrated. Preserve each intended view until navigation owners approve consolidation.'),
        group('schedule-reschedule', 'D', 'Reschedules compatibility route and filtered schedules view',
              ['frontend/src/pages/WorkReschedules.jsx', 'frontend/src/pages/WorkSchedules.jsx', 'frontend/src/App.jsx', 'frontend/src/config/navigation.js aliases /work-reschedules'],
              ['/work-schedules', '/work-reschedules', 'customer and contractor navigation'], 'Keep WorkSchedule and reschedule history canonical; retain old route or safely redirect preserving reschedule filter.'),
        group('invoice-receipt-entry', 'C', 'Two customer invoice receipt entry points',
              ['backend/billing/views.py:554 ContractorProjectReceiptView', 'backend/billing/views.py:641 record_invoice_receipt', 'backend/quotations/views.py:7286 InvoicePaymentListCreateView', 'backend/quotations/views.py:7280 sync_invoice_payments'],
              ['frontend/src/pages/ContractorRevenue.jsx', 'frontend/src/pages/Invoices.jsx', 'mobile/app/record/[module]/[id].tsx'],
              'Canonical InvoicePayment service should own amount, ownership, locking, idempotency and receipt sync. Retain both API contracts as adapters.'),
        group('finance-ledgers', 'B', 'Customer project finance, subcontract finance and employee wages',
              ['backend/quotations/models.py:2645 Invoice;2723 InvoicePayment;2760 ProjectReceipt', 'backend/outsourcing/models.py:502 SubcontractInvoice;570 SubcontractInvoicePayment;600 WageRecord', 'backend/jobs/models.py:338 ApplicatorLedgerEntry'],
              ['/contractor-revenue', '/invoices', '/subcontract-work-orders/:id', '/in-house-earnings'],
              'Keep separate economic counterparties and ledgers. Share only validated money utilities, never collapse records or totals.'),
        group('work-photos', 'B', 'Customer work-history photos and scheduled project photos',
              ['backend/quotations/models.py:1070 WorkPhoto attached to CustomerWorkHistory', 'backend/jobs/models.py:213 WorkPhoto attached to WorkSchedule'],
              ['frontend/src/pages/CustomerDetail.jsx', 'frontend/src/pages/WorkPhotos.jsx', 'mobile/src/screens/PainterWorkspaceScreen.tsx'],
              'Preserve two domain relationships; shared upload/render utility is possible after access-control review.'),
        group('portfolio-completion', 'B', 'Public completed-project portfolio versus operational completion',
              ['backend/accounts/models.py:624 ContractorCompletedProject', 'backend/jobs/models.py:107 WorkSchedule.Status.COMPLETED', 'frontend/src/config/navigation.js portfolio description'],
              ['/completed-projects', '/completed-work', '/contractor-profile/:bharathId', 'mobile projects module'],
              'Keep portfolio curation distinct from operational project completion; label mobile capability accurately.'),
        group('property-quotation-measurements', 'B', 'Live measurement entities versus quotation snapshots',
              ['backend/quotations/models.py:1399 PropertyMeasurement;1746 QuotationRoom;2282 PropertyRoom;2453 MeasurementSurface', 'backend/quotations/draft_serializers.py', 'backend/quotations/views.py QuotationRoomSyncView'],
              ['PropertyDetail', 'QuotationBuilder', 'QuotationEdit', 'mobile MeasurementsScreen', 'mobile MeasurementQuotationCreateScreen'],
              'PropertyMeasurement and rooms/surfaces remain canonical measurement records; quotation snapshots preserve agreed commercial history.'),
        group('provider-settings-routes', 'D', 'Provider/applicator settings legacy routes',
              ['frontend/src/App.jsx ProviderProfileRoute and LegacyPersonalSettingsRedirect', 'frontend/src/components/ProviderProfileRoute.jsx', 'frontend/src/pages/Settings.jsx'],
              ['/provider-profile', '/applicator-profile', '/settings', '/contractor-theme', '/appearance'],
              'Settings is canonical entry. Retain role-safe redirects and separate API profile boundaries.'),
        group('customer-contact-connection', 'B', 'Global customer identity, private saved contact, consent connection and property contact',
              ['backend/quotations/models.py:311 Customer;459 SavedCustomerContact;471 ContractorCustomerConnection;1251 PropertyContact'],
              ['Customers', 'CustomerConnections', 'PropertyAccess', 'CustomerDetail', 'call-inbox actions'],
              'Keep identity, private CRM metadata, consent lifecycle and property authorization distinct. Reuse scoped identity/phone helpers only.'),
        group('hiring-assignment', 'B', 'Job application, direct booking and schedule assignment',
              ['backend/jobs/models.py:166 WorkSchedulePainter;404 ApplicatorBooking;473 JobApplication', 'backend/jobs/views.py HiringOutcomeScheduleAssignmentView'],
              ['Jobs', 'JobActivity', 'ApplicatorBookings', 'PainterAssignments', 'mobile hiringOutcomes.ts'],
              'Use WorkSchedulePainter as operational assignment; preserve job application and booking as distinct hiring provenance.'),
        group('business-provider-profile', 'B', 'Business profile versus multi-trade provider profile',
              ['backend/accounts/models.py:425 ContractorProfile;660 ProviderProfile;762 ProviderServiceClaim'],
              ['Settings', 'ContractorNetwork', 'PublicContractorProfile', 'mobile SettingsScreen'],
              'Keep business/legal/bank details in ContractorProfile and trade/network publication in ProviderProfile; share orchestration rather than merge schema.'),
        group('job-seeking-route', 'D', 'Find-painter and seeking compatibility entry paths',
              ['frontend/src/App.jsx /find-painter redirect', 'frontend/src/config/navigation.js jobs /painter-seeking aliases', 'frontend/src/pages/PainterSeeking.jsx', 'frontend/src/pages/Jobs.jsx'],
              ['/find-painter', '/painter-seeking', '/jobs', '/applicator-bookings'],
              'Preserve route intent and existing links; redirect only with compatible role/filter semantics.'),
    ]
    effect = "useEffect(() => { if (routeParams.tab === 'ATTENDANCE') setTab('ATTENDANCE'); }, [routeParams.tab]);"
    groups[0]['baseline_evidence'] = {'identical_source': effect, 'occurrences_observed_before_correction': 2}
    groups[0]['current_occurrences'] = source(ROOT / 'mobile/src/screens/PainterWorkspaceScreen.tsx').count(effect)
    groups[0]['current_status'] = 'Fixed' if groups[0]['current_occurrences'] == 1 else 'Needs review'
    return groups


# Business module rows complement the complete raw models/routes/symbol inventories.
# Matching is for discoverability only: route/role authorization is evidenced by
# the raw view source, not inferred from a menu label.
BUSINESS = [
    ('Identity & registration', 'accounts', 'Register users and verify legal/email consent', 'BharathUser UserLegalConsent EmailDeliveryLog EmailOTPSetup', 'register/ legal/registration/', 'Register CustomerRegister Login', 'login', ['PUBLIC'], ['Profiles', 'Support'], 'B: consent, delivery and identity are distinct records'),
    ('Authentication & recovery', 'accounts', 'JWT login, password/recovery email and account lifecycle', 'BharathUser PasswordResetOTP', 'login/ google-login/ token/ forgot-password/ recovery-email/ change-password/ account/lifecycle/ me/', 'Login ForgotPassword RecoveryEmailSettings', 'login settings', ROLES, ['Support', 'Settings'], 'C: central auth helper; preserve route contracts'),
    ('Business and professional profiles', 'accounts', 'Business/customer identity, contractor/painter profiles and provider trade network', 'BharathUser ContractorProfile PainterProfile ProviderProfile ProviderServiceClaim', 'contractor-profile/ provider-profile/ business-settings/ profile-card/ customer-profile/', 'Settings ProfileCard CustomerProfile LegacyPersonalSettingsRedirect AppearanceSettings', 'SettingsScreen', ROLES[:-1], ['Directory', 'Quotations', 'Network'], 'B: business and provider records have separate purposes; D: legacy settings routes'),
    ('Directories and verification', 'accounts', 'Find contractors/painters and verify public credentials', 'BharathUser ContractorProfile PainterProfile', 'contractors/ painters/ verify/ verify-page/ profile-images/', 'Contractors Painters PublicContractorProfile', '', ROLES, ['Profiles', 'Jobs', 'Connections'], 'B: role-specific directories'),
    ('Portfolio and contractor reviews', 'accounts', 'Curated public completed projects and customer reviews', 'ContractorCompletedProject ContractorCustomerReview', 'profile-card/projects/ customer-reviews/', 'ContractorCompletedProjects CustomerContractorReviews PublicContractorProfile', '', ['CONTRACTOR', 'CUSTOMER', 'PUBLIC', 'ADMIN'], ['Profiles', 'Completed work'], 'B: portfolio differs from operational completion'),
    ('Private painter contacts', 'accounts', 'Save owned painter contact details', 'PainterContact', 'painter-contacts/', 'PainterContacts PainterContactDetail ShareContact', '', ['CONTRACTOR'], ['Call Inbox', 'Hiring'], 'B: private contact differs from employment'),
    ('Role menu visibility', 'accounts', 'Admin configuration of contractor/painter menu access', 'RoleMenuVisibility', 'menu-visibility/', 'Settings', 'AppProvider canOpenModule', ['ADMIN', 'CONTRACTOR', 'PAINTER'], ['Navigation', 'Subscription'], 'C: canonical navigation configuration'),
    ('Customers and CRM relationship', 'quotations', 'Global customer identity, owned contact and consent relationship lifecycle', 'Customer SavedCustomerContact ContractorCustomerConnection CustomerConnectionAudit CustomerShareLink', 'customers/ customer-link/ contractor/customer-connections/ customer/connection-requests/ customer/contractors/ admin/customer-connections/ clients/search/', 'Customers CustomerDetail CustomerConnections CustomerShareLink AdminCustomerConnections', 'ModuleScreen customers record customers', ['CONTRACTOR', 'CUSTOMER', 'ADMIN', 'PUBLIC'], ['Property', 'Quotation', 'Chat', 'Call Inbox'], 'B: identity, private contact and consent remain distinct'),
    ('Leads and opportunities', 'quotations', 'Sales pipeline and stages with optional service request/property source', 'Lead LeadStageHistory', 'leads/', 'Leads Opportunities OpportunityDetail NewOpportunity', 'ModuleScreen leads', ['CONTRACTOR'], ['Customers', 'Service requests', 'Site visits'], 'C: same Lead model across views; share lifecycle'),
    ('Followups and tasks', 'quotations', 'Customer and opportunity follow-up tasks', 'CustomerFollowUp', 'tasks/ customers/<int:customer_id>/follow-ups/', 'Tasks CustomerDetail', '', ['CONTRACTOR'], ['CRM dashboard', 'Leads'], 'B: tasks are separate from pipeline entities'),
    ('Site visits', 'quotations', 'Schedule customer/property sales visits', 'SiteVisit', 'site-visits/', 'SiteVisits', 'ScheduleProgressScreen', ['CONTRACTOR'], ['Customers', 'Property', 'Leads', 'Schedules'], 'B: visit differs from accepted work schedule'),
    ('Properties and property sharing', 'quotations', 'Site records, contact roles, permissioned shares and invitations', 'Property PropertyContact PropertyInvitation PropertyAccessAudit ApartmentCommunity', 'properties/ property-invitations/ customer-portal/properties/ customer-portal/property-share-requests/', 'Properties PropertyDetail CustomerProperties CustomerPropertyDetail PropertyAccess JoinProperty', 'PropertyCreateScreen ModuleScreen properties', ['CONTRACTOR', 'CUSTOMER', 'PUBLIC'], ['Customers', 'Measurement', 'Quotation'], 'B: PropertyContact authorization is not CRM connection'),
    ('Measurement records', 'quotations', 'Versioned site measurements, rooms, surfaces, openings and PDFs', 'PropertyMeasurement PropertyRoom MeasurementSurface MeasurementOpening', 'properties/<int:property_id>/measurement properties/<int:property_id>/rooms/ rooms/ measurements/ measurement-openings/ measurement-records/', 'PropertyDetail MeasurementCalculator MeasurementTrial', 'MeasurementsScreen PropertyCreateScreen', ['CONTRACTOR', 'CUSTOMER'], ['Property', 'Quotation', 'Sharing'], 'B: measured source versus agreed snapshots'),
    ('Measurement access requests', 'quotations', 'Approve controlled reuse of measurements', 'MeasurementAccessRequest', 'measurement-access/', 'MeasurementAccess', '', ['CUSTOMER', 'CONTRACTOR'], ['Property', 'Quotation'], 'B: consent workflow separate from property invitation'),
    ('Quotation lifecycle', 'quotations', 'Manual/measured quotation draft, revisions, customer decisions and PDFs', 'Quotation QuotationRoom QuotationItem', '<int:pk>/ draft/ create/ preview-pdf/ customer-portal/quotations/ <int:quotation_id>/rooms/sync/', 'Quotations QuotationBuilder QuotationEdit QuotationDetail CustomerQuotations CustomerQuotation CustomerQuotationHistory', 'ManualQuotationCreateScreen MeasurementQuotationCreateScreen record quotations', ['CONTRACTOR', 'CUSTOMER'], ['CRM', 'Measurement', 'Schedule', 'Invoice', 'Subcontract'], 'B: quotation snapshot intentionally copies historical dimensions/rates'),
    ('Work changes and project scopes', 'quotations', 'Customer-approved commercial changes and addressable service scopes', 'WorkChange WorkChangeItem ProjectScope', 'work-changes/ project-scopes/ current-scope/ customer-portal/work-changes/', 'WorkChanges', '', ['CONTRACTOR', 'CUSTOMER'], ['Quotation', 'Subcontract', 'Completed work'], 'B: agreement changes versus operational scope'),
    ('Master services and catalogue', 'quotations', 'Owned/global services, work descriptions, rates, paint masters and units', 'MasterDataBase Area MeasurementSurfaceType ServiceCategory ServiceType WorkDescription PaintType PaintBrand Unit PaintColor MasterDataSortPreference', 'areas/ measurement-surface-types/ service-categories/ service-types/ work-descriptions/ paint-types/ brands/ colors/ units/ master-data/ apartment-communities/', 'MasterServices ColorsShades', '', ['ADMIN', 'CONTRACTOR', 'CUSTOMER', 'PAINTER'], ['Quotation', 'Measurement', 'Provider profile'], 'B: hierarchy nodes and global/user overrides have different purpose'),
    ('Service requests', 'quotations', 'Customer service enquiries and contractor response', 'ServiceRequest', 'service-requests/', 'ServiceRequests', '', ['CUSTOMER', 'CONTRACTOR'], ['Connections', 'Leads'], 'B: enquiry differs from sales lead'),
    ('Chat and colour comparison', 'quotations', 'Role-scoped conversations, attachments, moderation and shade comparison', 'ChatConversation ChatMessage ChatAttachment ColourComparisonDraft', 'chat/ colour-comparison/', 'Chat ColorsShades', 'record messages', ['CONTRACTOR', 'CUSTOMER', 'PAINTER'], ['Connections', 'Support', 'Colours'], 'B: colour draft differs from sent message snapshot'),
    ('Notifications', 'quotations', 'Portal counts, notification history and push subscriptions', 'PortalNotification WebPushSubscription', 'portal-notifications/ notifications/ push-subscription/', 'Dashboard CustomerDashboard', 'AppProvider', ROLES[:-1], ['All business workflows'], 'B: notification records differ from source event logs'),
    ('Support and recovery workspace', 'quotations', 'Public/authenticated support tickets, messages, staff actions and audits', 'SupportTicket SupportTicketMessage SupportActionLog', 'support-tickets/ support-workspace/ support-staff/', 'SupportTickets SupportWorkspace SupportStaff', '', ROLES, ['Accounts', 'Customer connection', 'Chat'], 'B: support actions differ from general activity logs'),
    ('Operations administration', 'quotations', 'Admin people operations, dashboards, search, exports and integration key configuration', 'PlatformIntegrationSecret ActivityLog Customer', 'admin-dashboard/ admin-integrations/ global-search/ contractor-crm/dashboard/ customer-portal/dashboard/', 'Dashboard CustomerDashboard AdminIntegrations Contractors Painters', 'PremiumDashboard', ['ADMIN', 'CONTRACTOR', 'CUSTOMER'], ['Accounts', 'CRM', 'Finance'], 'B: role dashboards use different scopes'),
    ('Activity auditing', 'quotations', 'Record user actions, review flags and export activity', 'ActivityLog', 'activity-logs/', 'ActivityLog', '', ['CONTRACTOR', 'PAINTER', 'CUSTOMER', 'ADMIN'], ['All business modules'], 'B: immutable audit purpose versus operational state'),
    ('Customer work history', 'quotations', 'Historical customer work and associated photos', 'CustomerWorkHistory WorkPhoto', 'customers/<int:customer_id>/work-history/ work-history/', 'CustomerDetail', '', ['CONTRACTOR'], ['Customer connection', 'Photos'], 'B: distinct photo parent from WorkSchedule'),
    ('Contractor network', 'quotations', 'Consent-based contractor connections for subcontracting', 'ContractorConnection', 'contractor-connections/', 'ContractorNetwork', '', ['CONTRACTOR'], ['Provider profile', 'Subcontract'], 'B: contractor network differs from customer relationship'),
    ('Customer project invoices', 'quotations', 'Final customer invoices, receipt documents and payment allocations', 'Invoice InvoicePayment InvoiceNumberSequence', 'invoices/ customer-portal/invoices/', 'Invoices CustomerInvoices CustomerProjectAccount', 'ModuleScreen payments record payments', ['CONTRACTOR', 'CUSTOMER'], ['Quotation', 'Schedules', 'Revenue'], 'C: use one InvoicePayment mutation service across entry endpoints'),
    ('Hiring and applications', 'jobs', 'Job posts, applications, cancellations, transfers and mutual ratings', 'Job JobApplication JobTransferRequest', 'create/ list/ <int:job_id>/ applications/ transfers/ activity/', 'Jobs JobActivity', 'PainterWorkspaceScreen', ['CONTRACTOR', 'PAINTER'], ['Booking', 'Schedule assignment'], 'B: application is hiring provenance, not operational assignment'),
    ('Painter availability and bookings', 'jobs', 'Seeking posts, blocks and direct hiring offers', 'PainterSeekingPost ApplicatorBooking ApplicatorAvailabilityBlock', 'seeking/ applicator-profile/ applicator-availability/ applicator-bookings/', 'PainterSeeking ApplicatorAvailability ApplicatorBookings', 'PainterWorkspaceScreen', ['CONTRACTOR', 'PAINTER'], ['Accounts', 'Hiring', 'Schedules'], 'B: booking, seeking post and blocked availability differ'),
    ('Schedules and reschedules', 'jobs', 'Mutual date acceptance, payment advance and work progress', 'WorkSchedule WorkScheduleRescheduleHistory', 'work-schedules/', 'WorkSchedules WorkReschedules CompletedWork', 'ScheduleProgressScreen ModuleScreen projects', ['CONTRACTOR', 'CUSTOMER'], ['Quotation', 'Payment', 'Assignments'], 'D: reschedules path is compatible presentation over schedules'),
    ('Painter operational assignments', 'jobs', 'Assign hiring outcomes, accept/reject and record work progress', 'WorkSchedulePainter', 'my-assignments/ hiring-outcomes/ work-schedules/<int:pk>/painters/', 'PainterAssignments', 'PainterWorkspaceScreen ScheduleProgressScreen', ['CONTRACTOR', 'PAINTER'], ['Schedules', 'Job applications', 'Booking'], 'B: assignment is canonical execution with hiring source links'),
    ('Employee team and attendance', 'jobs', 'In-house employment, daily attendance, review and adjustment provenance', 'ContractorApplicatorTeam ApplicatorAttendance ApplicatorAttendanceDecision', 'my-team/ in-house-applicators/ my-in-house-employment/', 'ApplicatorTeam InHouseApplicators InHouseEmployeeCreate InHouseEmployeeDetail', 'EmployeeAttendanceScreen PainterWorkspaceScreen', ['CONTRACTOR', 'PAINTER'], ['Accounts', 'Schedules', 'Earnings'], 'B: contacts/referrals differ from employment'),
    ('Employee earnings and ledger', 'jobs', 'Approved attendance earnings, manual bonuses, adjustments, payments and advances', 'ApplicatorLedgerEntry', 'my-in-house-earnings/ in-house-applicators/<int:pk>/ledger/', 'InHouseEarnings InHouseEmployeeDetail', 'PainterWorkspaceScreen EmployeeAttendanceScreen', ['CONTRACTOR', 'PAINTER'], ['Attendance', 'Schedules'], 'B: wages separate from customer or subcontract finance'),
    ('Work photos and reviews', 'jobs', 'Schedule-linked progress photos and assignment reviews', 'WorkPhoto WorkReview', 'work-photos/ work-reviews/', 'WorkPhotos WorkReviews', 'PainterWorkspaceScreen', ['CONTRACTOR', 'PAINTER', 'CUSTOMER', 'ADMIN'], ['Schedules', 'Assignment', 'Reports'], 'B: progress photo differs from customer history photo'),
    ('Operations reporting', 'jobs', 'Role-scoped operational reporting and painter dashboard', 'WorkSchedule WorkSchedulePainter ApplicatorAttendance ApplicatorLedgerEntry', 'reports/ applicator-dashboard/', 'Reports Dashboard', 'PainterWorkspaceScreen', ['CONTRACTOR', 'ADMIN', 'PAINTER'], ['Jobs', 'Quotations', 'Finance'], 'C: share aggregation definitions where report totals coincide'),
    ('Subscription plans and entitlements', 'billing', 'Plan management, usage quotas and subscription activation', 'BillingPlan Subscription', 'me/ plans/ assignments/ contractor-packages/', 'Billing AdminBilling ContractorPackages', '', ['CONTRACTOR', 'PAINTER', 'ADMIN'], ['Quotation', 'Jobs', 'Employees', 'Settings'], 'B: subscription finance differs from customer revenue'),
    ('Subscription billing and revenue', 'billing', 'Package requests, payment review, invoice/receipt docs and revenue', 'PackageRequest BillingNotification', 'package-requests/ notifications/read/ revenue/', 'AdminRevenue AdminBilling ContractorPackages', '', ['ADMIN', 'CONTRACTOR', 'PAINTER'], ['Subscription', 'Notifications'], 'B: separate economic counterparty'),
    ('Customer payments and project revenue', 'billing', 'Capture quotation receipts and aggregate project finance for contractor/customer', 'ProjectReceipt Invoice InvoicePayment', 'contractor-revenue/ customer-finance/ customers/', 'ContractorRevenue CustomerInvoices CustomerProjectAccount', 'record payments', ['CONTRACTOR', 'CUSTOMER'], ['Quotation', 'Invoice', 'Schedule advances'], 'C: central InvoicePayment service; preserve quotation receipt origin'),
    ('Advertisements', 'billing', 'Manage active placed adverts', 'Advertisement', 'advertisements/', 'Dashboard', '', ['ADMIN', 'CONTRACTOR', 'PAINTER'], ['Dashboard'], 'B: independent marketing placement'),
    ('Subcontract allocation and work orders', 'outsourcing', 'Offer catalogue, scope allocations, draft pricing, shares and state machine', 'SubcontractWorkOrder SubcontractWorkOrderScope OutsourcingReferenceSequence', 'work-orders/', 'SubcontractWorkOrders SubcontractWorkOrderDetail', 'ModuleScreen subcontracts record subcontracts', ['CONTRACTOR', 'ADMIN'], ['Network', 'Quotation', 'Project scopes'], 'B: immutable shared snapshots differ from source project scope'),
    ('Subcontract assignments and completion', 'outsourcing', 'Receiving contractor employees, evidence, corrections and additional-work decisions', 'WorkOrderAssignment WorkOrderCompletion WorkOrderCompletionScope CorrectionRequest AdditionalWorkRequest WorkOrderEvent', 'assignments/ my-assignments/ corrections/ additional-work/ events/ transition/', 'SubcontractWorkOrderDetail PainterAssignments', 'record subcontracts', ['CONTRACTOR', 'PAINTER', 'ADMIN'], ['Work orders', 'Employees', 'Project scope'], 'B: subcontract assignment differs from direct schedule assignment'),
    ('Subcontract commercial ledger', 'outsourcing', 'B2B quotes, invoices, payments and separately tracked employee wages', 'SubcontractQuote SubcontractQuoteLine SubcontractInvoice SubcontractInvoicePayment WageRecord', 'quotes/ quote-decisions/ invoices/ payments/ wages/', 'SubcontractWorkOrderDetail', 'record subcontracts (view/action subset)', ['CONTRACTOR', 'ADMIN'], ['Work orders', 'Receiving employees'], 'B: keep contractor-to-contractor ledger separate'),
    ('Call inbox', 'call_inbox', 'Idempotent call capture, contact lookup and link/create/dismiss/block actions', 'CallInboxEvent BlockedCaller', 'events/ customers/ shared-contact-lookup/', 'CallInbox ShareContact', '', ['CONTRACTOR'], ['Customers', 'Leads', 'Private contacts'], 'B: captured call event differs from persisted customer identity'),
]


def inventory_rows(data, routes, web, mobile):
    rows = []
    for title, app, purpose, names, terms, pages, screens, roles, connected, risk in BUSINESS:
        modelnames = names.split()
        matches = [m['qualified_name'] for m in data['models'] if m['name'] in modelnames]
        terms = terms.split()
        apis = [r['route'] for r in routes if r['app'] == app and any(t in r['pattern'] for t in terms)]
        if title == 'Quotation lifecycle':
            exact = {'', '<int:pk>/', '<int:pk>/draft/', '<int:pk>/pdf/', '<int:pk>/submit/',
                     'create/', 'preview-pdf/', '<int:quotation_id>/rooms/sync/'}
            apis = [r['route'] for r in routes if r['app'] == app and
                    (r['pattern'] in exact or r['pattern'].startswith('customer-portal/quotations/'))]
        # Exact page component mapping, plus mobile screen references; raw inventories remain authoritative.
        webmatches = [r['route'] for r in web if r['page'] in pages.split()]
        mobilematches = [r['path'] for r in mobile if any(t in r['path'] for t in screens.split())] if screens else []
        rows.append({'MODULE': title, 'APP': app, 'PURPOSE': purpose, 'DATA_MODEL': matches,
                     'API': apis, 'WEB_PAGE': webmatches, 'MOBILE_SCREEN': mobilematches,
                     'MOBILE_CAPABILITY': screens or 'No dedicated native capability found; web route exists where listed.',
                     'ROLES': roles, 'CONNECTED_MODULES': connected, 'DUPLICATION_RISK': risk})
    return rows


def audit_findings():
    return [
        {'id': 'INV-FIN-001', 'priority': 'HIGH', 'status': 'FIXED_IN_SOURCE; PostgreSQL regression evidence in verification artifacts',
         'title': 'Subcontract payments read stale invoice totals without row lock',
         'source': ['backend/outsourcing/views.py:632 WorkOrderPaymentView.post', 'backend/outsourcing/workflow.py:325 record_payment', 'backend/outsourcing/models.py:570 SubcontractInvoicePayment'],
         'trigger': 'Two payment requests load the same invoice before either transaction commits.',
         'effect': 'Both can pass the same balance check, insert payment rows, then overwrite cached amount_paid and balance with stale totals. Repeated network requests also lack a durable idempotency key.',
         'recommendation': 'Lock and refetch invoice inside transaction before authorization/balance checks and mutation; add optional nullable idempotency key with conflict/replay checks. Verify concurrency using PostgreSQL; leave stored records untouched.'},
        {'id': 'INV-FIN-002', 'priority': 'HIGH', 'status': 'FIXED_IN_SOURCE; PostgreSQL regression evidence in verification artifacts',
         'title': 'One-invoice-per-work-order check is not atomic',
         'source': ['backend/outsourcing/views.py:617 WorkOrderInvoiceView.create', 'backend/outsourcing/models.py:521 SubcontractInvoice.work_order'],
         'trigger': 'Concurrent invoice creation for one completed order.',
         'effect': 'Both requests can pass exists() before insert. ForeignKey allows both records despite intended one-invoice behavior.',
         'recommendation': 'Lock parent work order and check existing invoices inside one atomic transaction. Existing stored audit shows no multiple subcontract invoices/order; avoid historical schema constraint unless separately approved.'},
        {'id': 'INV-DATA-001', 'priority': 'HIGH', 'status': 'CONFIRMED_STORED_DATA; manual reconciliation required',
         'title': 'Stored customer invoice cache differs from payment ledger',
         'source': ['output/application-audit/inventory.json database_audit.checks.invoice_cached_paid_mismatch'],
         'record_ids': {'invoice_id': 5}, 'cached_paid': '46108.50', 'payment_sum': '47108.50',
         'recommendation': 'Preserve source payments and cached financial history; owner must decide reconciliation from original payment evidence. Do not infer which record is wrong.'},
        {'id': 'INV-DATA-002', 'priority': 'MEDIUM', 'status': 'CONFIRMED_STORED_DATA; manual review required',
         'title': 'Completed schedule assignment lacks completion timestamp',
         'record_ids': {'assignment_id': 41},
         'source': ['output/application-audit/inventory.json database_audit.checks.completed_assignment_missing_timestamp'],
         'recommendation': 'Retain historical status and missing date; do not fabricate timestamps.'},
    ]


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    previous = OUT / 'inventory.json'
    baseline_path = OUT / 'inventory-baseline.json'
    if previous.exists() and not baseline_path.exists():
        initial = json.loads(previous.read_text(encoding='utf-8'))
        baseline = {'captured_inventory_at_utc': initial['generated_at_utc'],
                    'scope': 'Initial source inventory before subcontract finance corrections; contains concurrent audit tooling additions, not a clean checkout.',
                    'counts': initial['counts'], 'api_routes_by_app': {r['app']: r['api_route_count'] for r in initial['app_summaries']},
                    'database_sha256': initial['database_audit']['sha256_before'],
                    'python_source_files': initial['python_source_files']}
        baseline_path.write_text(json.dumps(baseline, indent=2) + '\n', encoding='utf-8')
    data = extract_source()
    routes = api_routes(data)
    nav = navigation()
    web = frontend_routes(nav)
    frontend = client_sources(ROOT / 'frontend/src')
    mobile = client_sources(ROOT / 'mobile/src') + client_sources(ROOT / 'mobile/app')
    db = db_audit(data['models'])
    business = inventory_rows(data, routes, web, mobile)
    mobile_screens = [x for x in mobile if '/screens/' in x['path'] or '/app/' in x['path']]
    result = {
        'generated_at_utc': dt.datetime.now(dt.timezone.utc).isoformat(),
        'scope': 'Six installed Django apps; production web and native routes, runtime Python symbols, source services/serializers, read-only stored SQLite database.',
        'methodology': 'AST inspection without Django imports; JSX/TS route and call-site extraction; explicit business-domain mapping; no API calls or database writes.',
        'counts': {'apps': len(APPS), 'business_modules': len(business), 'python_source_files': len(data['files']),
                   'python_symbols': len(data['symbols']), 'concrete_models': sum(not m['abstract'] for m in data['models']),
                   'api_route_patterns': len(routes), 'api_route_methods_excluding_implicit_HEAD_OPTIONS': sum(len(r['methods']) for r in routes),
                   'frontend_route_patterns': len(web), 'frontend_production_route_patterns': sum(not r['development_only'] for r in web),
                   'navigation_entries': len(nav), 'native_route_files': sum('/app/' in r['path'] for r in mobile_screens),
                   'native_screen_components': sum('/screens/' in r['path'] for r in mobile_screens)},
        'app_summaries': [{'app': app, 'models': [m['name'] for m in data['models'] if m['app'] == app and not m['abstract']],
                           'api_route_count': sum(r['app'] == app for r in routes),
                           'business_modules': [r['MODULE'] for r in business if r['APP'] == app]} for app in APPS],
        'module_inventory': business, 'model_inventory': data['models'], 'api_routes': routes,
        'frontend_routes': web, 'navigation_entries': nav, 'frontend_source_inventory': frontend,
        'mobile_screen_map': mobile_screens, 'mobile_source_inventory': mobile,
        'python_source_files': data['files'], 'python_symbols': data['symbols'], 'serializers': data['serializers'],
        'services': data['services'], 'parse_errors': data['errors'],
        'duplicate_classification_legend': {'A': 'True duplicate — same purpose and behavior',
            'B': 'Legitimate separate module — similar appearance but different business purpose',
            'C': 'Shared functionality — should use common service/component',
            'D': 'Legacy compatibility path — retain or safely redirect'},
        'duplicate_candidate_groups': duplicate_candidates(),
        'actionable_findings': audit_findings(),
        'verification_artifacts': {
            'subcontract_red': 'output/application-audit/subcontract-red-final.log (20 tests: 19 failures, 1 error before fixes)',
            'subcontract_first_green': 'output/application-audit/subcontract-green.log (20 tests: OK)',
            'subcontract_final': 'output/application-audit/subcontract-verification.json',
            'baseline_source_snapshot': 'output/application-audit/inventory-baseline.json',
        },
        'database_audit': db,
        'native_role_coverage': {
            'CONTRACTOR': 'Dashboard, 12 module entries and dedicated create/measurements/schedules/attendance/settings flows; inspect mobile screen map for current actions.',
            'PAINTER': 'PainterWorkspaceScreen assignment/job/application/booking/attendance/earnings tabs and progress-photo upload.',
            'CUSTOMER': 'Connected account placeholder only (mobile/app/role.tsx); no dedicated workspace.',
            'ADMIN': 'Connected account placeholder only (mobile/app/role.tsx); no dedicated workspace.',
            'SUPPORT': 'Connected account placeholder only (mobile/app/role.tsx); no dedicated workspace.',
            'PUBLIC': 'Login/development demo; production web registration/recovery/public profile/share routes have no native equivalents.'},
        'coverage_gaps': [
            'Static inventory proves reachability and declared behavior only. It does not prove browser/native runtime behavior, keyboard use, contrast, authorization, race freedom or cross-role end-to-end results.',
            'Navigation roles are visibility metadata; ProtectedRoute checks authentication only. API/view authority checks remain the security boundary and must be tested independently.',
            'Python symbols include tests/management commands for source completeness; these are not counted as live API endpoints.',
            'Frontend/mobile endpoint references are literal/template strings only; dynamically constructed paths require caller inspection. No automatic dead-code conclusions are made.',
            'Model schema comparison covers declared concrete model fields and missing tables; it does not fully compare inherited field defaults, all constraints/index semantics or migration reversibility.',
            'Unapplied SQLite migrations prevent source-link and approval-history checks. Management commands were inspected, not executed through normal ORM against the incompatible stored schema.',
            'Legacy payment text matches and unlinked scope IDs require manual decisions; no customer/source mappings were inferred or written.',
            'Customer/Admin/Support native screens are placeholders; native/web feature parity is incomplete.',
            'No production database, production API, real mobile device, external integrations, queued offline replay or push delivery exercised by this inventory script.',
        ],
    }
    (OUT / 'inventory.json').write_text(json.dumps(result, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    print(json.dumps({'artifact': 'output/application-audit/inventory.json', 'counts': result['counts'],
                      'api_routes_by_app': {r['app']: r['api_route_count'] for r in result['app_summaries']},
                      'database_file_unchanged': db['database_file_unchanged'],
                      'legacy_allocation_summary': db['payment_allocation_reconciliation']['summary'],
                      'schema_gap_models': len(db['schema_gaps']), 'database_check_statuses': dict(collections.Counter(r['status'] for r in db['checks']))}, indent=2))


if __name__ == '__main__':
    main()
