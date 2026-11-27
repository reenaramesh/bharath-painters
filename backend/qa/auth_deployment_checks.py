"""Offline deployment guard matrix. Synthetic settings, no business DB or mail.

This verifies guard behavior, not the configuration of an actual hosting account.
Run real `manage.py check --deploy` separately in the intended deployment.
"""
import json
import os
from pathlib import Path
import subprocess
import sys


backend = Path(__file__).resolve().parents[1]
base = {
    **os.environ,
    "DATABASE_URL": "postgresql://synthetic@127.0.0.1:1/synthetic_no_connection",
    "DJANGO_DEBUG": "false",
    "DJANGO_SECRET_KEY": "phase4-offline-synthetic-key-not-a-production-secret-2026",
    "EMAIL_PROVIDER": "BREVO",
    "AUTH_EMAIL_ENABLED": "true",
    "BREVO_CONTROLLED_TEST_ENABLED": "false",
    "BREVO_TEST_RECIPIENT": "", "BREVO_TEST_OTP_ENABLED": "false",
    "PASSWORD_RECOVERY_DELIVERY_MODE": "queued",
    "BREVO_API_KEY": "synthetic-not-a-real-api-key",
    "BREVO_LIVE_ENABLED": "true",
    "BREVO_SANDBOX": "false",
    "DEFAULT_FROM_EMAIL": "sender@example.com",
    "FRONTEND_URL": "https://app.example.com",
    "CORS_ALLOWED_ORIGINS": "https://app.example.com",
    "CSRF_TRUSTED_ORIGINS": "https://app.example.com",
    "DJANGO_ALLOWED_HOSTS": "api.example.com",
    "BHARATH_PUBLIC_BACKEND_URL": "https://api.example.com",
    "DJANGO_CACHE_BACKEND": "django.core.cache.backends.redis.RedisCache",
    "DJANGO_CACHE_LOCATION": "redis://synthetic-cache.internal:6379/0",
    "WEB_PUSH_VAPID_PUBLIC_KEY": "", "WEB_PUSH_VAPID_PRIVATE_KEY": "",
    "SECURE_SSL_REDIRECT": "true", "SESSION_COOKIE_SECURE": "true", "CSRF_COOKIE_SECURE": "true",
}
cases = [
    ("synthetic ready config (no provider call)", {}, ""),
    ("email deliberately disabled", {"AUTH_EMAIL_ENABLED": "false", "BREVO_API_KEY": "", "BREVO_LIVE_ENABLED": "false"}, ""),
    ("controlled harmless test only", {"AUTH_EMAIL_ENABLED": "false", "BREVO_CONTROLLED_TEST_ENABLED": "true", "BREVO_TEST_RECIPIENT": "synthetic@gmail.com"}, ""),
    ("controlled OTP test only", {"AUTH_EMAIL_ENABLED": "false", "BREVO_CONTROLLED_TEST_ENABLED": "true", "BREVO_TEST_RECIPIENT": "synthetic@gmail.com", "BREVO_TEST_OTP_ENABLED": "true"}, ""),
    ("controlled mode rejects public email", {"BREVO_CONTROLLED_TEST_ENABLED": "true", "BREVO_TEST_RECIPIENT": "synthetic@gmail.com"}, "accounts.E013"),
    ("controlled mode rejects multiple recipients", {"AUTH_EMAIL_ENABLED": "false", "BREVO_CONTROLLED_TEST_ENABLED": "true", "BREVO_TEST_RECIPIENT": "one@gmail.com,two@gmail.com"}, "accounts.E013"),
    ("production file backend", {"EMAIL_PROVIDER": "DJANGO", "EMAIL_BACKEND": "django.core.mail.backends.filebased.EmailBackend"}, "accounts.E001"),
    ("missing Brevo key", {"BREVO_API_KEY": ""}, "accounts.E004"),
    ("production sandbox", {"BREVO_SANDBOX": "true"}, "accounts.E005"),
    ("live sending not enabled", {"BREVO_LIVE_ENABLED": "false"}, "accounts.E006"),
    ("unsafe email-link origin", {"FRONTEND_URL": "http://localhost:5173"}, "accounts.E007"),
    ("missing custom CORS origin", {"CORS_ALLOWED_ORIGINS": "https://other.example.com"}, "accounts.E008"),
    ("process-local security cache", {"DJANGO_CACHE_BACKEND": "django.core.cache.backends.locmem.LocMemCache"}, "accounts.E009"),
    ("insecure cookies", {"SESSION_COOKIE_SECURE": "false"}, "accounts.E010"),
    ("wildcard proxy trust", {"AUTH_TRUSTED_PROXY_CIDRS": "0.0.0.0/0"}, "accounts.E010"),
    ("SQLite production database", {"DATABASE_URL": "sqlite:///:memory:"}, "accounts.E011"),
    ("synchronous production recovery", {"PASSWORD_RECOVERY_DELIVERY_MODE": "sync"}, "accounts.E012"),
    ("Render debug mode", {"RENDER": "true", "DJANGO_DEBUG": "true"}, "Set DJANGO_DEBUG=false on Render"),
]
failed = False
for label, overrides, expected_error in cases:
    result = subprocess.run([sys.executable, "manage.py", "check", "--deploy"],
                            cwd=backend, env={**base, **overrides}, capture_output=True, text=True)
    output = result.stdout + result.stderr
    passed = (result.returncode != 0 and expected_error in output) if expected_error else result.returncode == 0
    failed |= not passed
    # Do not emit environment values, provider credentials or tracebacks.
    print(json.dumps({"case": label, "pass": passed, "exit_code": result.returncode,
                      "expected_error": expected_error, "local_cache_warning": "accounts.W002" in output}))
raise SystemExit(1 if failed else 0)
