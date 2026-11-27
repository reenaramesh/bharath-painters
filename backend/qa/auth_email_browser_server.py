"""Disposable loopback-only auth server for the real file-email browser check.

Never uses the application's database, media, cache or email credentials.
"""
import argparse
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--port", type=int, default=18001)
parser.add_argument("--queued-recovery", action="store_true")
args = parser.parse_args()
backend = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(backend))
os.environ["DJANGO_SETTINGS_MODULE"] = "config.settings"
os.environ["PYTHON_DOTENV_DISABLED"] = "1"
os.environ["DJANGO_DEBUG"] = "true"
os.environ["EMAIL_PROVIDER"] = "DJANGO"
os.environ["RENDER"] = "false"
os.environ["DJANGO_SECRET_KEY"] = "auth-browser-only-synthetic-signing-key-never-use-in-production-2026"
os.environ["BREVO_API_KEY"] = ""
os.environ["BREVO_LIVE_ENABLED"] = "false"
os.environ["WEB_PUSH_VAPID_PUBLIC_KEY"] = ""
os.environ["WEB_PUSH_VAPID_PRIVATE_KEY"] = ""

from django.conf import settings

qa_parent = backend / ".qa-temp"
qa_parent.mkdir(exist_ok=True)
with TemporaryDirectory(prefix="auth-browser-", dir=qa_parent) as state:
    settings.DATABASES = {"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": str(Path(state) / "test.sqlite3")}}
    settings.EMAIL_BACKEND = "django.core.mail.backends.filebased.EmailBackend"
    settings.EMAIL_FILE_PATH = str(Path(state) / "emails")
    settings.DEFAULT_FROM_EMAIL = "Bharath Painters <local@example.invalid>"
    settings.AUTH_EMAIL_ENABLED = True
    settings.BREVO_CONTROLLED_TEST_ENABLED = False
    settings.BREVO_TEST_RECIPIENT = ""
    settings.BREVO_TEST_OTP_ENABLED = False
    settings.PASSWORD_RECOVERY_DELIVERY_MODE = "queued" if args.queued_recovery else "sync"
    settings.MEDIA_ROOT = str(Path(state) / "media")
    settings.CACHES = {"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}}
    settings.PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]
    # Browser retries share one IP across runs; default production rates are
    # tested separately by the API regression suite, not relaxed in the app.
    settings.REST_FRAMEWORK = {**settings.REST_FRAMEWORK, "DEFAULT_THROTTLE_RATES": {
        **settings.REST_FRAMEWORK["DEFAULT_THROTTLE_RATES"],
        **{name: "100/hour" for name in ("registration", "login", "recovery_request", "recovery_verify", "password_confirm")},
    }}
    settings.ALLOWED_HOSTS = ["127.0.0.1", "localhost"]
    settings.FRONTEND_URL = "http://localhost:5173"
    settings.SECURE_SSL_REDIRECT = False
    import django
    django.setup()
    from django.apps import apps
    from django.core.management import call_command
    from accounts.models import EmailOTPSetup
    settings.MIGRATION_MODULES = {app.label: None for app in apps.get_app_configs()}
    call_command("migrate", run_syncdb=True, verbosity=0)
    EmailOTPSetup.objects.create(is_active=True, resend_seconds=1, max_per_hour=50,
                                from_email="local@example.invalid", sender_domain="example.invalid")
    if args.queued_recovery:
        # Fixture-only worker uses this disposable DB and file email, never live
        # credentials. Production uses process_auth_emails as a separate worker.
        import threading
        import time
        from django.db import close_old_connections
        from accounts.recovery_queue import process_recovery_request
        def fixture_worker():
            while True:
                close_old_connections()
                process_recovery_request()
                time.sleep(0.1)
        threading.Thread(target=fixture_worker, daemon=True).start()
    print(f"AUTH_QA_EMAIL_DIRECTORY={settings.EMAIL_FILE_PATH}", flush=True)
    call_command("runserver", f"127.0.0.1:{args.port}", use_reloader=False, verbosity=1)
