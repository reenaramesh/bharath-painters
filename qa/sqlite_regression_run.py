"""Run backend regressions on a fresh in-memory SQLite DB; no business DB access."""
import os
from pathlib import Path
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "output/application-audit"
sys.path.insert(0, str(ROOT / "backend"))
os.environ["DJANGO_SETTINGS_MODULE"] = "config.settings"
from django.conf import settings

settings.DATABASES = {"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": ":memory:"}}
settings.PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]
settings.MEDIA_ROOT = tempfile.mkdtemp(prefix="sqlite-regression-media-", dir=OUT)
settings.STATIC_ROOT = tempfile.mkdtemp(prefix="sqlite-regression-static-", dir=OUT)
settings.EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"
import django

django.setup()
from django.core.management import call_command
from django.test.runner import DiscoverRunner

call_command("collectstatic", interactive=False, verbosity=0)
raise SystemExit(DiscoverRunner(verbosity=2, interactive=False).run_tests(sys.argv[1:]))
