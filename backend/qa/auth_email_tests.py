"""Isolated auth tests: ephemeral schema, private media, no real email or business DB.

Run: venv\\Scripts\\python.exe qa\\auth_email_tests.py [test labels]
This validates current-model workflows, not historical data migrations.
"""
import os
from pathlib import Path
import sys
import unittest
from urllib.parse import urlsplit
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
os.environ["DJANGO_SETTINGS_MODULE"] = "config.settings"
os.environ["PYTHON_DOTENV_DISABLED"] = "1"
# Fixture JWT/setup/reset tokens must never be signed with a deployment key.
os.environ["RENDER"] = "false"
os.environ["DJANGO_SECRET_KEY"] = "auth-qa-only-synthetic-signing-key-never-use-in-production-2026"
os.environ["BREVO_API_KEY"] = ""
os.environ["BREVO_LIVE_ENABLED"] = "false"
os.environ["WEB_PUSH_VAPID_PUBLIC_KEY"] = ""
os.environ["WEB_PUSH_VAPID_PRIVATE_KEY"] = ""
qa_url = os.environ.get("AUTH_QA_POSTGRES_URL")
if qa_url:
    # Only the local cluster provisioned by auth_postgres_tests.py is accepted.
    parsed = urlsplit(qa_url)
    cluster = Path(os.environ.get("AUTH_QA_CLUSTER_DIR", "")).resolve()
    qa_root = Path(__file__).resolve().parents[1] / ".qa-temp"
    marker = cluster / "auth-test-only.marker"
    if (parsed.hostname != "127.0.0.1" or parsed.username != "auth_phase5_test"
            or parsed.path != "/auth_phase5" or not cluster.is_relative_to(qa_root.resolve())
            or not marker.is_file() or marker.read_text() != os.environ.get("AUTH_QA_RUN_NONCE")):
        raise SystemExit("Refusing an unverified authentication test database.")
os.environ["DATABASE_URL"] = qa_url or "sqlite:///:memory:"
os.environ["DJANGO_DEBUG"] = "true"
os.environ["EMAIL_PROVIDER"] = "DJANGO"

from django.conf import settings

settings.EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"
settings.AUTH_EMAIL_ENABLED = True
settings.BREVO_CONTROLLED_TEST_ENABLED = False
settings.BREVO_TEST_RECIPIENT = ""
settings.BREVO_TEST_OTP_ENABLED = False
settings.PASSWORD_RECOVERY_DELIVERY_MODE = "sync"
settings.SECURE_SSL_REDIRECT = False
settings.DATABASES["default"]["CONN_MAX_AGE"] = 0
settings.CACHES = {"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}}
settings.PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]

import django
django.setup()
from django.apps import apps
from django.test.runner import DiscoverRunner
from django.core.cache import cache


class IsolatedAuthResult(unittest.TextTestResult):
    def startTest(self, test):
        # Database TestCase rollback does not clear cache-backed throttle state.
        # Keep requests within each test shared; isolate separate test scenarios.
        cache.clear()
        super().startTest(test)


class AuthRunner(DiscoverRunner):
    def get_test_runner_kwargs(self):
        return {**super().get_test_runner_kwargs(), "resultclass": IsolatedAuthResult}

# Current models suffice for auth workflows; never run historical CRM data jobs.
settings.MIGRATION_MODULES = {app.label: None for app in apps.get_app_configs()}
with TemporaryDirectory(prefix="bharath-auth-tests-") as private_media:
    settings.MEDIA_ROOT = private_media
    settings.EMAIL_FILE_PATH = str(Path(private_media) / "emails")
    labels = sys.argv[1:] or [
        "accounts.test_auth_audit", "accounts.test_auth_throttles", "accounts.test_auth_email_workflows",
        "accounts.tests", "accounts.test_email_setup", "accounts.test_email_transport",
        "accounts.test_linked_registration_consent", "jobs.test_employee_activation",
        "jobs.test_employee_account_links", "accounts.test_business_settings",
        "accounts.test_production_infrastructure", "accounts.test_queued_recovery", "accounts.test_auth_concurrency",
        "accounts.test_controlled_brevo",
    ]
    raise SystemExit(AuthRunner(verbosity=1, interactive=False, debug_mode=True).run_tests(labels))
