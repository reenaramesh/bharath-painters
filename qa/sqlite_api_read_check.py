"""Audit GET endpoints against an enforced read-only snapshot, never the business DB."""
import collections
import argparse
import datetime
import hashlib
import json
import logging
import os
from pathlib import Path
import re
import sqlite3
import sys
import tempfile
import traceback

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "output/application-audit"
OUT.mkdir(parents=True, exist_ok=True)
SOURCE = ROOT / "backend/db.sqlite3"
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--allow-snapshot-writes", action="store_true",
                    help="Permit existing GET side effects on the disposable copy only.")
args = parser.parse_args()
artifact = "sqlite-api-copy-check" if args.allow_snapshot_writes else "sqlite-api-read-check"
source_hash = hashlib.sha256(SOURCE.read_bytes()).hexdigest()
fd, name = tempfile.mkstemp(prefix="sqlite-api-read-", suffix=".sqlite3", dir=OUT)
os.close(fd)
SNAPSHOT = Path(name)
with sqlite3.connect(SOURCE.resolve().as_uri() + "?mode=ro", uri=True) as source:
    source.execute("PRAGMA query_only=ON")
    with sqlite3.connect(SNAPSHOT) as snapshot:
        source.backup(snapshot)
snapshot_hash = hashlib.sha256(SNAPSHOT.read_bytes()).hexdigest()
sys.path.insert(0, str(ROOT / "backend"))
os.environ["DJANGO_SETTINGS_MODULE"] = "config.settings"
from django.conf import settings

settings.DATABASES = {"default": {"ENGINE": "django.db.backends.sqlite3",
    "NAME": SNAPSHOT.resolve().as_uri() + ("?mode=rw" if args.allow_snapshot_writes else "?mode=ro"),
    "OPTIONS": {"uri": True}}}
settings.MEDIA_ROOT = tempfile.mkdtemp(prefix="sqlite-api-media-", dir=OUT)
settings.ALLOWED_HOSTS = ["testserver", "localhost", "127.0.0.1"]
settings.DEBUG = False
settings.EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"
settings.CACHES = {"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}}
import django

django.setup()
logging.disable(logging.CRITICAL)
from django.db import connections
from django.db.backends.signals import connection_created
from django.urls import URLResolver, get_resolver
from rest_framework.test import APIClient
from accounts.models import BharathUser
from quotations.models import Customer, Property, Quotation, Invoice, PropertyMeasurement
from jobs.models import ContractorApplicatorTeam, WorkSchedule, Job
from outsourcing.models import SubcontractWorkOrder


def readonly(sender, connection, **kwargs):
    with connection.cursor() as cursor:
        cursor.execute("PRAGMA query_only=ON")


if not args.allow_snapshot_writes:
    connection_created.connect(readonly, weak=False)


def routes(patterns, prefix=""):
    for pattern in patterns:
        path = prefix + str(pattern.pattern)
        if isinstance(pattern, URLResolver):
            yield from routes(pattern.url_patterns, path)
        elif path.startswith("api/"):
            view = getattr(pattern.callback, "cls", None) or getattr(pattern.callback, "view_class", None)
            actions = getattr(pattern.callback, "actions", {})
            if view and (hasattr(view, "get") or "get" in actions):
                yield path


result = {"captured_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
          "source_opened_readonly": True, "snapshot": SNAPSHOT.name,
          "snapshot_writable": args.allow_snapshot_writes,
          "scope": "GET only; concrete list endpoints plus sampled existing object details. Not write/workflow verification.",
          "checks": [], "absent_roles": []}
all_routes = list(routes(get_resolver().url_patterns))
roles = [None] + list(BharathUser.Roles.values)
try:
    for role in roles:
        user = None
        if role:
            candidates = BharathUser.objects.filter(role=role, is_active=True).order_by("-is_verified", "pk")
            if role == "CONTRACTOR":
                # Include the owner of the reported property, when present.
                owner = Property.objects.filter(pk=59).values_list("contractor_id", flat=True).first()
                user = candidates.filter(pk=owner).first()
            user = user or candidates.first()
            if not user:
                result["absent_roles"].append(role)
                continue
        client = APIClient()
        if user:
            client.force_authenticate(user=user)
        targets = {"/" + route for route in all_routes if "<" not in route}
        if user and role == "CONTRACTOR":
            samples = [
                (Property.objects.filter(contractor=user), "/api/quotations/properties/{pk}/", ["rooms/", "measurements/", "measurement-records/"]),
                (Customer.objects.filter(contractor=user), "/api/quotations/customers/{pk}/", []),
                (Quotation.objects.filter(contractor=user), "/api/quotations/{pk}/", ["current-scope/"]),
                (Invoice.objects.filter(contractor=user), "/api/quotations/invoices/{pk}/", ["payments/"]),
                (ContractorApplicatorTeam.objects.filter(contractor=user), "/api/jobs/in-house-applicators/{pk}/", ["attendance/", "ledger/", "history/"]),
                (WorkSchedule.objects.filter(quotation__contractor=user), "/api/jobs/work-schedules/{pk}/painters/", []),
                (Job.objects.filter(contractor=user), "/api/jobs/{pk}/applications/", []),
                (SubcontractWorkOrder.objects.filter(main_contractor=user), "/api/outsourcing/work-orders/{pk}/", ["scopes/", "assignments/", "wages/", "quotes/", "invoices/", "payments/", "events/"]),
            ]
            for queryset, template, suffixes in samples:
                for pk in queryset.order_by("pk").values_list("pk", flat=True)[:3]:
                    target = template.format(pk=pk)
                    targets.add(target)
                    targets.update(target + suffix for suffix in suffixes)
        for target in sorted(targets):
            item = {"role": role or "PUBLIC", "path": target}
            try:
                response = client.get(target)
                item["status"] = response.status_code
                if getattr(response, "streaming", False):
                    for _ in response.streaming_content:
                        pass
                response.close()
            except Exception as error:
                message = str(error)
                # Error text can contain SQL values; persist only known schema/runtime signatures.
                if re.search(r"no such (column|table)|readonly database|has no attribute|Cannot resolve keyword|Unsupported lookup", message):
                    item["error"] = message[:350]
                item["exception"] = type(error).__name__
                item["status"] = 500
                item["frames"] = [{"path": str(Path(frame.filename).relative_to(ROOT)) if Path(frame.filename).is_relative_to(ROOT) else Path(frame.filename).name,
                                   "line": frame.lineno, "function": frame.name}
                                  for frame in traceback.extract_tb(error.__traceback__)[-8:]]
                item["classification"] = "GET_ATTEMPTED_WRITE" if "readonly database" in message else "ERROR"
            result["checks"].append(item)
        print(json.dumps({"role": role or "PUBLIC", "checked": len(targets), "errors": sum(x["status"] >= 500 for x in result["checks"] if x["role"] == (role or "PUBLIC"))}), flush=True)
finally:
    connections.close_all()
    result["snapshot_unchanged"] = snapshot_hash == hashlib.sha256(SNAPSHOT.read_bytes()).hexdigest()
    result["source_changed_during_check"] = source_hash != hashlib.sha256(SOURCE.read_bytes()).hexdigest()
    result["status_counts"] = dict(collections.Counter(x["status"] for x in result["checks"]))
    result["error_counts"] = dict(collections.Counter(x.get("classification", "HTTP_500") for x in result["checks"] if x["status"] >= 500))
    (OUT / (artifact + ".json")).write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps({key: result[key] for key in ["status_counts", "error_counts", "snapshot_unchanged", "source_changed_during_check"]}))
