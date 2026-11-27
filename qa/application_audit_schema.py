"""Review audit migrations only in a newly created disposable PostgreSQL database."""
import io
import json
import os
from pathlib import Path
import sys
from urllib.parse import urlsplit, urlunsplit

import psycopg2
from psycopg2 import sql

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "output/application-audit"
info = json.loads((OUT / "postgres-connection.json").read_text())
parsed = urlsplit(info["url"])
assert parsed.hostname == "127.0.0.1" and parsed.port == info["port"]
database = "test_bharath_audit_schema_review"
admin = psycopg2.connect(info["url"])
admin.autocommit = True
with admin.cursor() as cursor:
    cursor.execute("SELECT 1 FROM pg_database WHERE datname = %s", (database,))
    if cursor.fetchone():
        raise RuntimeError("Schema review database already exists; preserve it and use a fresh name")
    cursor.execute(sql.SQL("CREATE DATABASE {} TEMPLATE template0").format(sql.Identifier(database)))
admin.close()
os.environ["DATABASE_URL"] = urlunsplit(parsed._replace(path="/" + database))
os.environ["DJANGO_SETTINGS_MODULE"] = "config.settings"
sys.path.insert(0, str(ROOT / "backend"))
import django
django.setup()
from django.core.management import call_command
from django.db import connection
from django.db.migrations.executor import MigrationExecutor

assert connection.settings_dict["NAME"] == database
call_command("migrate", interactive=False, verbosity=1)
executor = MigrationExecutor(connection)
latest = executor.loader.graph.leaf_nodes()
previous = [(app, migration) for app, migration in latest if app not in {"quotations", "outsourcing"}]
previous += [("quotations", "0123_project_scope_source_references"),
             ("outsourcing", "0005_workordercompletionscope_completion_scope_accepted_lte_reported")]
executor.migrate(previous)
old = executor.loader.project_state(previous).apps
customer = old.get_model("quotations", "Customer").objects.create(
    name="Synthetic migration history", mobile="9011700900", normalized_mobile="+919011700900")
property_obj = old.get_model("quotations", "Property").objects.create(customer_id=customer.pk, name="Preserved site")
record = old.get_model("quotations", "PropertyMeasurement").objects.create(
    property_id=property_obj.pk, version=7, reference_no="AUDIT-MIGRATION-7", notes="Preserve agreed history")
room = old.get_model("quotations", "PropertyRoom").objects.create(
    property_id=property_obj.pk, measurement_record_id=record.pk, name="Preserved room", idempotency_key="historical-room")
executor = MigrationExecutor(connection)
executor.migrate(latest)
current = executor.loader.project_state(latest).apps
saved = current.get_model("quotations", "PropertyMeasurement").objects.get(pk=record.pk)
child = current.get_model("quotations", "PropertyRoom").objects.get(pk=room.pk)
assert (saved.version, saved.edit_revision, saved.notes) == (7, 0, "Preserve agreed history")
assert (child.name, child.idempotency_key, child.idempotency_revision, child.idempotency_fingerprint) == (
    "Preserved room", "historical-room", None, None)
# Repeat backwards/forwards with preserved legacy rows. Rollback intentionally
# removes new metadata; replay remains disabled until activation is approved.
MigrationExecutor(connection).migrate(previous)
MigrationExecutor(connection).migrate(latest)
call_command("check", verbosity=1)
call_command("makemigrations", check=True, dry_run=True, verbosity=1)
result = {"database": database, "migration_roundtrip": "PASS", "synthetic_history_preserved": True,
          "historical_version": 7, "initial_edit_revision": 0,
          "legacy_child_acknowledgement": None, "business_database_activated": False,
          "rollback_limit": "New revision, fingerprint and payment-key metadata would be lost on rollback; keep replay disabled."}
(OUT / "schema-review-result.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
print(json.dumps(result))
connection.close()
