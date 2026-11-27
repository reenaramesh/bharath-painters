"""Disposable loopback QA server. No business DB, real email or analytics fixtures."""
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

backend = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(backend))
os.environ.update(DJANGO_SETTINGS_MODULE='config.settings', PYTHON_DOTENV_DISABLED='1',
                  DATABASE_URL='sqlite:///:memory:', DJANGO_DEBUG='true', RENDER='false',
                  DJANGO_SECRET_KEY='analytics-disposable-browser-test-key-2026-only',
                  EMAIL_PROVIDER='DJANGO', BREVO_API_KEY='', BREVO_LIVE_ENABLED='false')
from django.conf import settings
settings.ALLOWED_HOSTS = ['127.0.0.1', 'localhost']
settings.SECURE_SSL_REDIRECT = False
settings.PASSWORD_HASHERS = ['django.contrib.auth.hashers.MD5PasswordHasher']
settings.CACHES = {'default': {'BACKEND': 'django.core.cache.backends.locmem.LocMemCache'}}
settings.EMAIL_BACKEND = 'django.core.mail.backends.locmem.EmailBackend'
settings.AUTH_EMAIL_ENABLED = False
import django
django.setup()
from django.apps import apps
from django.core.management import call_command
from django.contrib.auth import get_user_model
from accounts.models import ContractorProfile
from quotations.models import Customer

qa_root = backend / '.qa-temp'
qa_root.mkdir(exist_ok=True)
with TemporaryDirectory(prefix='analytics-browser-', dir=qa_root) as directory:
    settings.DATABASES['default']['NAME'] = str(Path(directory) / 'qa.sqlite3')
    settings.MEDIA_ROOT = str(Path(directory) / 'media')
    settings.MIGRATION_MODULES = {app.label: None for app in apps.get_app_configs()}
    call_command('migrate', run_syncdb=True, verbosity=0)
    User = get_user_model()
    contractor = User.objects.create_user(mobile='9000000201', password='Analytics-QA-Only-2026', role='CONTRACTOR', first_name='Analytics', is_verified=True, verification_status='VERIFIED', bharath_id='BP-QA-CONTRACTOR')
    User.objects.create_user(mobile='9000000202', password='Analytics-QA-Only-2026', role='ADMIN', first_name='Analytics Admin', bharath_id='BP-QA-ADMIN')
    ContractorProfile.objects.create(user=contractor, company_name='QA Painting', owner_name='Analytics QA')
    for index in range(45):
        Customer.objects.create(contractor=contractor, name=f'QA Customer {index+1:02}', mobile=f'910000{index:04}', city='Bengaluru')
    print('ANALYTICS_QA_READY: zero initial analytics events; isolated business fixtures only.', flush=True)
    call_command('runserver', '127.0.0.1:18007', use_reloader=False, verbosity=1)
