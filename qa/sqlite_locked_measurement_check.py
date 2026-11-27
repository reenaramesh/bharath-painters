"""Verify existing locked-content/submission policy on a disposable SQLite copy."""
import hashlib
import json
import logging
import os
from pathlib import Path
import sqlite3
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "output/application-audit"
SOURCE = ROOT / "backend/db.sqlite3"
before = hashlib.sha256(SOURCE.read_bytes()).hexdigest()
fd, name = tempfile.mkstemp(prefix="locked-policy-copy-", suffix=".sqlite3", dir=OUT)
os.close(fd)
COPY = Path(name)
with sqlite3.connect(SOURCE.resolve().as_uri() + "?mode=ro", uri=True) as source:
    source.execute("PRAGMA query_only=ON")
    with sqlite3.connect(COPY) as destination:
        source.backup(destination)
sys.path.insert(0, str(ROOT / "backend"))
os.environ["DJANGO_SETTINGS_MODULE"] = "config.settings"
from django.conf import settings

settings.DATABASES = {"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": str(COPY)}}
settings.ALLOWED_HOSTS = ["testserver"]
settings.EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"
import django

django.setup()
logging.disable(logging.CRITICAL)
from django.core.serializers.json import DjangoJSONEncoder
from django.db import connections
from rest_framework.test import APIClient
from quotations.models import PropertyMeasurement, PropertyRoom, MeasurementSurface, MeasurementOpening

record = PropertyMeasurement.objects.select_related("contractor").filter(
    property_id=59, status="LOCKED", submitted_at__isnull=True).order_by("pk").first()
assert record, "Existing locked/unsubmitted reproduction no longer present; do not infer policy from a different record"
client = APIClient()
client.force_authenticate(record.contractor)


def content_digest():
    rows = [list(PropertyRoom.objects.filter(measurement_record=record).order_by("pk").values()),
            list(MeasurementSurface.objects.filter(measurement_record=record).order_by("pk").values()),
            list(MeasurementOpening.objects.filter(surface__measurement_record=record).order_by("pk").values())]
    return hashlib.sha256(json.dumps(rows, cls=DjangoJSONEncoder, sort_keys=True).encode()).hexdigest()


proof = {"source_opened_readonly": True, "snapshot": COPY.name, "snapshot_writable": True,
         "record_id": record.pk, "scope": "Real copied locked record; source business database never selected by Django"}
try:
    content_before = content_digest()
    revision = record.edit_revision
    submit_url = f"/api/quotations/measurement-records/{record.pk}/submit/"
    response = client.post(submit_url, {"expected_revision": revision}, format="json")
    assert response.status_code == 200, response.status_code
    record.refresh_from_db()
    assert record.status == "LOCKED" and record.submitted_at
    assert record.edit_revision == revision + 1
    acknowledged_revision = record.edit_revision
    rejected = client.post(f"/api/quotations/properties/59/rooms/?measurement={record.pk}",
                           {"name": "Must not be saved", "expected_revision": acknowledged_revision}, format="json")
    assert rejected.status_code == 400, rejected.status_code
    retry = client.post(submit_url, {"expected_revision": acknowledged_revision}, format="json")
    assert retry.status_code == 200
    record.refresh_from_db()
    assert record.edit_revision == acknowledged_revision
    assert content_digest() == content_before
    proof.update(result="PASS", submission_status=response.status_code, locked_content_write_status=rejected.status_code,
                 retry_status=retry.status_code, locked_status_preserved=True, content_unchanged=True,
                 retry_revision_unchanged=True)
finally:
    connections.close_all()
    proof["source_changed_during_check"] = before != hashlib.sha256(SOURCE.read_bytes()).hexdigest()
    (OUT / "sqlite-locked-submission-policy.json").write_text(json.dumps(proof, indent=2), encoding="utf-8")
    print(json.dumps(proof))
