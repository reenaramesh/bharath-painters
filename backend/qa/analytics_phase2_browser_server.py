"""Disposable loopback Phase 2 fixtures; never reads .env or a business database.

Run with the QA Python environment. The browser, not this script, emits analytics.
Session metadata stays in ignored backend/.qa-temp; no tokens are printed.
"""
import json
import os
from datetime import timedelta
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND))
os.environ.update(
    DJANGO_SETTINGS_MODULE='config.settings', PYTHON_DOTENV_DISABLED='1',
    DATABASE_URL='sqlite:///:memory:', DJANGO_DEBUG='true', RENDER='false',
    DJANGO_SECRET_KEY='phase2-disposable-browser-only-synthetic-key-2026',
    EMAIL_PROVIDER='DJANGO', BREVO_API_KEY='', BREVO_LIVE_ENABLED='false',
    BREVO_CONTROLLED_TEST_ENABLED='false', AUTH_EMAIL_ENABLED='false',
    WEB_PUSH_VAPID_PUBLIC_KEY='', WEB_PUSH_VAPID_PRIVATE_KEY='',
)
from django.conf import settings

settings.ALLOWED_HOSTS = ['127.0.0.1', 'localhost', 'testserver']
settings.SECURE_SSL_REDIRECT = False
settings.PASSWORD_HASHERS = ['django.contrib.auth.hashers.MD5PasswordHasher']
settings.CACHES = {'default': {'BACKEND': 'django.core.cache.backends.locmem.LocMemCache'}}
settings.EMAIL_BACKEND = 'django.core.mail.backends.locmem.EmailBackend'
settings.AUTH_EMAIL_ENABLED = False
settings.CORS_ALLOWED_ORIGINS = ['http://127.0.0.1:5179']
settings.REST_FRAMEWORK['DEFAULT_THROTTLE_RATES']['login'] = '1000/minute'

import django
django.setup()
from django.apps import apps
from django.core.management import call_command
from django.utils import timezone
from accounts.models import BharathUser, ContractorProfile, PainterProfile
from application_analytics.models import AnalyticsEvent, AnalyticsSession
from billing.models import BillingPlan, Subscription
from jobs.models import ContractorApplicatorTeam, Job, WorkSchedule, WorkSchedulePainter
from quotations.models import (
    Area, ContractorCustomerConnection, Customer, MeasurementSurface,
    PaintBrand, PaintType, Property, PropertyContact, PropertyMeasurement,
    PropertyRoom, Quotation, QuotationItem, ServiceCategory, Unit, WorkDescription,
)

root = BACKEND / '.qa-temp'
root.mkdir(exist_ok=True)
with TemporaryDirectory(prefix='analytics-phase2-', dir=root, ignore_cleanup_errors=True) as directory:
    database = Path(directory) / 'qa.sqlite3'
    settings.DATABASES['default']['NAME'] = str(database)
    settings.MEDIA_ROOT = str(Path(directory) / 'media')
    settings.MIGRATION_MODULES = {app.label: None for app in apps.get_app_configs()}
    call_command('migrate', run_syncdb=True, verbosity=0)
    today = timezone.localdate()
    password = 'Phase2-QA-Only-2026'
    accounts = {}
    users = {}
    for index, (label, role) in enumerate([
        ('contractor', 'CONTRACTOR'), ('admin', 'ADMIN'), ('painter', 'PAINTER'),
        ('customer', 'CUSTOMER'), ('employee', 'PAINTER'), ('owner', 'CUSTOMER'),
    ], start=1):
        mobile = f'90000003{index:02}'
        user = BharathUser.objects.create_user(
            mobile=mobile, password=password, role=role,
            first_name=f'Phase2 QA {label.title()}', bharath_id=f'BP-P2-{label.upper()}',
            is_verified=True, verification_status='VERIFIED',
        )
        users[label] = user
        accounts[label] = {'id': user.pk, 'mobile': mobile, 'bharath_id': user.bharath_id, 'role': role}
        if role == 'PAINTER':
            PainterProfile.objects.create(user=user, experience_years=5, skills='Interior painting',
                                          daily_wage=700, preferred_locations='Bengaluru')
    contractor = users['contractor']
    ContractorProfile.objects.create(user=contractor, company_name='Phase2 QA Painting', owner_name='Phase2 QA Contractor')
    plan = BillingPlan.objects.create(name='Disposable QA', audience='CONTRACTOR', billing_cycle='FREE',
        measurement_access=True, property_creation_access=True, work_schedules_access=True,
        register_applicator_access=True, seeking_applicators_access=True, contractor_job_access=True)
    Subscription.objects.create(user=contractor, plan=plan, start_date=today-timedelta(days=1))
    customer = Customer.objects.create(name='Phase2 QA Owner', mobile=users['owner'].mobile, portal_user=users['owner'])
    connection = ContractorCustomerConnection.objects.create(customer=customer, contractor=contractor,
        status='CONNECTED', requested_by=users['owner'], connected_at=timezone.now(), approved_at=timezone.now())
    site = Property.objects.create(contractor=contractor, customer=customer, connection=connection,
        name='Phase2 Shared Home', address='Disposable QA address', city='Bengaluru', pincode='560001')
    PropertyContact.objects.get_or_create(property=site, customer=customer, defaults={
        'role': 'PRIMARY', 'is_primary': True, 'status': 'ACTIVE',
        'access_level': 'FULL_ACCESS', 'added_by': users['owner']})
    shared_customer = Customer.objects.create(name='Phase2 QA Shared Viewer', mobile=users['customer'].mobile,
        portal_user=users['customer'])
    shared = PropertyContact.objects.create(property=site, customer=shared_customer,
        role='AUTHORIZED_CONTACT', status='ACTIVE', access_level='VIEW_ONLY', added_by=users['owner'])
    area = Area.objects.create(name='Living room', painting_area='INTERIOR')
    record = PropertyMeasurement.objects.create(property=site, contractor=contractor, connection=connection,
        status='IN_PROGRESS', created_by=contractor)
    room = PropertyRoom.objects.create(property=site, measurement_record=record, name=area.name)
    surface = MeasurementSurface.objects.create(property=site, measurement_record=record, room=room,
        surface_type='WALL', work_area='INTERIOR', length=10, breadth=8)
    category = ServiceCategory.objects.create(name='Painting')
    unit = Unit.objects.create(name='sq ft')
    category.units.add(unit)
    PaintType.objects.create(name='QA Interior Emulsion', service_category=category, default_price=20)
    PaintBrand.objects.create(name='QA Brand')
    WorkDescription.objects.create(name='Apply emulsion to prepared walls', service_category=category)
    # This existing quotation is only the employee's work fixture. The contractor
    # journey must create a second quotation through the actual builder UI.
    quote = Quotation.objects.create(contractor=contractor, customer=customer, property=site,
        connection=connection, quotation_number='PHASE2-EMPLOYEE-WORK', status='IN_PROGRESS', grand_total=1600)
    QuotationItem.objects.create(quotation=quote, description='Employee work fixture', quantity=80, rate=20)
    schedule = WorkSchedule.objects.create(quotation=quote, proposed_by=contractor,
        proposed_start_date=today, proposed_end_date=today+timedelta(days=2),
        status='IN_PROGRESS', payment_status='CONFIRMED', customer_accepted=True, contractor_accepted=True)
    membership = ContractorApplicatorTeam.objects.create(contractor=contractor, painter=users['employee'],
        employment_type='IN_HOUSE', employee_code='P2-EMPLOYEE', salary_basis='DAILY', salary_amount=700,
        joined_on=today-timedelta(days=5))
    assignment = WorkSchedulePainter.objects.create(schedule=schedule, painter=users['employee'],
        status='IN_PROGRESS', wage_type='DAILY', agreed_wage=700, work_started_at=timezone.now())
    job = Job.objects.create(contractor=contractor, title='Phase2 QA Painting Job',
        description='Disposable real application verification', service_type='Painting', location='Bengaluru',
        city='Bengaluru', pincode='560001', job_type='DAILY', daily_wage=700,
        start_date=today, estimated_days=2, status='OPEN')
    assert AnalyticsEvent.objects.count() == 0 and AnalyticsSession.objects.count() == 0
    metadata = {'accounts': accounts, 'password': password, 'database': str(database),
        'property': site.pk, 'measurement': record.pk, 'surface': surface.pk, 'room': room.pk,
        'shared_contact': shared.pk, 'membership': membership.pk, 'schedule': schedule.pk,
        'assignment': assignment.pk, 'job': job.pk, 'initial_quotation': quote.pk,
        'initial_events': 0, 'today': str(today)}
    (root / 'analytics-phase2-fixtures.json').write_text(json.dumps(metadata), encoding='utf-8')
    print('ANALYTICS_PHASE2_READY: isolated business fixtures; zero analytics events; port 18017.', flush=True)
    call_command('runserver', '127.0.0.1:18017', use_reloader=False, verbosity=0)
