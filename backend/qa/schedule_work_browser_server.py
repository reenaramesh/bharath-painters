"""Loopback-only fixture server. Never reads .env or an existing database."""
import json
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

backend = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(backend))
os.environ.update(DJANGO_SETTINGS_MODULE="config.settings", PYTHON_DOTENV_DISABLED="1",
    DJANGO_DEBUG="true", RENDER="false", DATABASE_URL="sqlite:///:memory:",
    DJANGO_SECRET_KEY="schedule-browser-only-synthetic-key-never-production",
    BREVO_API_KEY="", BREVO_LIVE_ENABLED="false", AUTH_EMAIL_ENABLED="false",
    EMAIL_PROVIDER="DJANGO", BREVO_CONTROLLED_TEST_ENABLED="false",
    WEB_PUSH_VAPID_PUBLIC_KEY="", WEB_PUSH_VAPID_PRIVATE_KEY="")
from django.conf import settings

root = backend / ".qa-temp"
root.mkdir(exist_ok=True)
with TemporaryDirectory(prefix="schedule-browser-", dir=root) as directory:
    settings.DATABASES["default"]["NAME"] = str(Path(directory) / "fixture.sqlite3")
    settings.EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"
    settings.MEDIA_ROOT = str(Path(directory) / "media")
    settings.CACHES = {"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}}
    settings.PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]
    settings.SECURE_SSL_REDIRECT = False
    settings.ALLOWED_HOSTS = ["127.0.0.1", "localhost", "testserver"]
    settings.CORS_ALLOWED_ORIGINS = ["http://127.0.0.1:5178"]
    import django
    django.setup()
    from django.apps import apps
    from django.core.management import call_command
    settings.MIGRATION_MODULES = {app.label: None for app in apps.get_app_configs()}
    call_command("migrate", run_syncdb=True, verbosity=0)
    from rest_framework.test import APIClient
    from rest_framework_simplejwt.tokens import RefreshToken
    from jobs.test_schedule_work_items import ScheduleWorkItemTests
    scenario = ScheduleWorkItemTests()
    scenario.client = APIClient()
    scenario.setUp()
    if '--categories' in sys.argv:
        from accounts.models import ContractorProfile
        ContractorProfile.objects.get_or_create(user=scenario.owner, defaults={'company_name':'Schedule QA Painting','owner_name':'Schedule QA Contractor'})
        from quotations.models import QuotationItem
        scenario.item.custom_service_category = 'Painting'
        scenario.item.custom_service_type = 'Interior painting'
        scenario.item.custom_product_type = 'Interior emulsion'
        scenario.item.custom_unit = 'sq ft'
        scenario.item.specification_details = {'kind':'group', 'surface':'WALL', 'contributions':[
            {'room_name':'Living room', 'quantity':100}, {'room_name':'Bedroom', 'quantity':20}]}
        scenario.item.save()
        QuotationItem.objects.create(quotation=scenario.quote, description='Floor cleaning',
            custom_service_category='Cleaning', quantity=60, rate=10)
        from quotations.serializers import QuotationSerializer
        QuotationSerializer().calculate_totals(scenario.quote)
    scenario.owner.first_name = "Schedule QA Contractor"
    scenario.owner.is_verified = True
    scenario.owner.verification_status = "VERIFIED"
    scenario.owner.save()
    payload = scenario.payload()
    payload["note"] = "PRIVATE-SCHEDULE-QA-NOTE"
    scenario.save_line(payload)
    from jobs.models import ContractorApplicatorTeam, WorkSchedule, WorkSchedulePainter
    from quotations.models import Quotation, QuotationItem
    from django.utils import timezone
    start_quote = Quotation.objects.create(contractor=scenario.owner, customer=scenario.customer,
        property=scenario.site, quotation_number="STEPS-START-QA", status="ACCEPTED")
    start_item = QuotationItem.objects.create(quotation=start_quote, description="Bedroom walls", quantity=80, rate=20)
    start_quote.grand_total = 1600
    start_quote.save(update_fields=["grand_total"])
    quotation_actions = Quotation.objects.create(contractor=scenario.owner, customer=scenario.customer,
        property=scenario.site, quotation_number="QUOTATION-SCHEDULE-QA", status="ACCEPTED", grand_total=2400)
    QuotationItem.objects.create(quotation=quotation_actions, description="Quotation work dates test", quantity=120, rate=20)
    start_schedule = WorkSchedule.objects.create(quotation=start_quote, proposed_by=scenario.owner,
        proposed_start_date=timezone.localdate(), proposed_end_date=timezone.localdate(),
        status="PENDING", payment_status="NOT_REQUESTED", contractor_accepted=False, customer_accepted=False)
    ContractorApplicatorTeam.objects.create(contractor=scenario.owner, painter=scenario.worker, employment_type="IN_HOUSE")
    start_assignment = WorkSchedulePainter.objects.create(schedule=start_schedule, painter=scenario.worker, status="ASSIGNED")
    start_url = f"/api/jobs/work-schedules/{start_schedule.pk}/work-items/"
    initial = scenario.client.get(start_url).data["items"][0]
    response = scenario.client.patch(f"{start_url}{start_item.pk}/", {"version":0, "scope_token":initial["scope_token"],
        "steps":[{**payload["steps"][0],"status":"NOT_STARTED"}], "note":""}, format="json")
    assert response.status_code == 200
    sessions = {}
    for name, user in (("contractor", scenario.owner), ("customer", scenario.portal), ("painter", scenario.worker)):
        user.is_verified = True; user.verification_status = "VERIFIED"; user.save()
        token = RefreshToken.for_user(user)
        sessions[name] = {"user": {"id":user.pk,"role":user.role,"is_verified":True,"verification_status":"VERIFIED","first_name":user.first_name},
                          "access":str(token.access_token),"refresh":str(token)}
    metadata = root / "schedule-browser-session.json"
    metadata.write_text(json.dumps({"sessions":sessions,"schedule":scenario.schedule.pk,"item":scenario.item.pk,"start_assignment":start_assignment.pk,"quotation_actions":quotation_actions.pk}), encoding="utf-8")
    print("Disposable schedule browser fixture ready on 127.0.0.1:18016", flush=True)
    call_command("runserver", "127.0.0.1:18016", use_reloader=False, verbosity=0)
