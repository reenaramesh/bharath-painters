"""Run an isolated API with disposable customer/painter walkthrough fixtures."""
import json
import os
import sys
from datetime import timedelta
from pathlib import Path
from secrets import randbelow, token_urlsafe
from uuid import uuid4

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
from django.conf import settings

database = settings.BASE_DIR / ".qa-temp/customer-save-browser.sqlite3"
assert database.exists(), "Create the disposable browser database first"
settings.DATABASES["default"]["NAME"] = str(database)
settings.EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"
settings.MEDIA_ROOT = settings.BASE_DIR / ".qa-temp/customer-painter-media"
settings.WEBPUSH_SETTINGS = {}
settings.REST_FRAMEWORK["DEFAULT_THROTTLE_RATES"]["login"] = "1000/minute"
settings.STORAGES["staticfiles"] = {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"}
import django
django.setup()
from django.core.files.base import ContentFile
from django.core.management import call_command
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APIClient
from accounts.models import BharathUser, ContractorProfile, PainterProfile
from quotations.models import Customer, Lead, Property, Quotation
from jobs.models import ContractorApplicatorTeam, WorkPhoto, WorkSchedule, WorkSchedulePainter

call_command("migrate", interactive=False, verbosity=0)
run = uuid4().hex[:6]
password = token_urlsafe(18)
users, accounts = {}, {}
for label, role in (("a", "CONTRACTOR"), ("b", "CONTRACTOR"), ("employee", "PAINTER"), ("freelance", "PAINTER"), ("declined", "PAINTER"), ("unassigned", "PAINTER")):
    mobile = f"9{randbelow(10**9):09d}"
    user = BharathUser.objects.create_user(mobile=mobile, password=password, role=role,
        first_name=f"QA {label.title()} {run}", is_verified=True, verification_status="VERIFIED")
    if role == "CONTRACTOR":
        ContractorProfile.objects.get_or_create(user=user, defaults={"company_name": f"QA {label.upper()} Painting {run}"})
    else:
        PainterProfile.objects.get_or_create(user=user)
    users[label] = user
    accounts[label] = {"identifier": user.mobile, "password": password}
mobile = f"9{randbelow(10**9):09d}"
api = APIClient(HTTP_HOST="localhost")
contact_ids = []
for label in ("a", "b"):
    api.force_authenticate(users[label])
    response = api.post(reverse("customer-list-create"), {"mobile": mobile, "name": f"{label.upper()} private client {run}"}, format="json")
    assert response.status_code in (200, 201), response.data
    contact_ids.append(response.data["id"])
assert contact_ids[0] == contact_ids[1]
customer = Customer.objects.get(pk=contact_ids[0])
portal = customer.portal_user
portal.set_password(password); portal.is_active = True; portal.is_verified = True
portal.verification_status = "VERIFIED"; portal.save()
accounts["customer"] = {"identifier": portal.mobile, "password": password}
records = {}
for label in ("a", "b"):
    owner = users[label]
    site = Property.objects.create(contractor=owner, customer=customer, name=f"{label.upper()} site {run}", address=f"{label.upper()} private address")
    lead = Lead.objects.create(contractor=owner, customer=customer, property=site, title=f"QA painting {label} {run}", description="Interior walls and ceiling", source="REFERRAL")
    quote = Quotation.objects.create(contractor=owner, customer=customer, property=site, lead=lead,
        quotation_number=f"QA-CP-{run}-{label}", status="IN_PROGRESS", grand_total=5000, notes=f"{label.upper()} private scope")
    schedule = WorkSchedule.objects.create(quotation=quote, proposed_by=owner,
        proposed_start_date=timezone.localdate(), proposed_end_date=timezone.localdate()+timedelta(days=1),
        status="IN_PROGRESS", payment_status="CONFIRMED")
    records[label] = {"quote": quote.pk, "schedule": schedule.pk, "lead": lead.pk, "property": site.pk}
schedule = WorkSchedule.objects.get(pk=records["b"]["schedule"])
member = ContractorApplicatorTeam.objects.create(contractor=users["b"], painter=users["employee"],
    employment_type="IN_HOUSE", employee_code=f"QA-{run}", salary_basis="DAILY", salary_amount=700, joined_on=timezone.localdate())
for label in ("employee", "freelance", "declined"):
    assignment = WorkSchedulePainter.objects.create(schedule=schedule, painter=users[label],
        status="DECLINED" if label == "declined" else "IN_PROGRESS", wage_type="DAILY", agreed_wage=750,
        work_started_at=timezone.now() if label != "declined" else None)
    records[label] = {"assignment": assignment.pk}
photo = WorkPhoto.objects.create(schedule=schedule, uploaded_by=users["b"], caption="QA progress photo")
# A tiny valid PNG; media remains inside the disposable fixture directory.
import base64
photo.image.save("sample.png", ContentFile(base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+jRZkAAAAASUVORK5CYII=")))
fixture = {"run": run, "accounts": accounts, "records": records, "customer": customer.pk, "member": member.pk, "photo": photo.pk, "today": str(timezone.localdate())}
(settings.BASE_DIR / ".qa-temp/customer-painter-fixtures.json").write_text(json.dumps(fixture), encoding="utf-8")
print("Isolated customer/painter fixtures prepared", flush=True)
call_command("runserver", "127.0.0.1:8007", use_reloader=False, verbosity=1)
