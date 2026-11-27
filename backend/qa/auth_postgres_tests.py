"""Provision a separate loopback-only PostgreSQL cluster; never use existing DBs.

Retains test files under .qa-temp and stops only its own cluster. Requires local
PostgreSQL binaries; does not access the installed Windows service or credentials.
"""
import argparse
import json
import os
from pathlib import Path
import secrets
import socket
import subprocess
import sys
import tempfile

import psycopg2

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--pg-bin", type=Path, default=Path(r"C:\Program Files\PostgreSQL\18\bin"))
parser.add_argument("--skip-migration-rehearsal", action="store_true", help="Run current-model auth tests only; do not claim historical migration coverage.")
parser.add_argument("labels", nargs="*")
args = parser.parse_args()
backend = Path(__file__).resolve().parents[1]
qa_root = backend / ".qa-temp"
qa_root.mkdir(exist_ok=True)
cluster = Path(tempfile.mkdtemp(prefix="phase5-pg-", dir=qa_root))
nonce = secrets.token_urlsafe(32)
(cluster / "auth-test-only.marker").write_text(nonce)
with socket.socket() as listener:
    listener.bind(("127.0.0.1", 0))
    port = listener.getsockname()[1]
pg_ctl = args.pg_bin / "pg_ctl.exe"
started = False

def command(arguments):
    result = subprocess.run([str(arg) for arg in arguments], cwd=backend, capture_output=True, text=True)
    if result.returncode:
        raise RuntimeError("Disposable PostgreSQL command failed; inspect retained test logs.")
    return result

try:
    init = command([args.pg_bin / "initdb.exe", "-D", cluster / "data", "-U", "auth_phase5_test",
                    "-A", "trust", "--encoding=UTF8", "--locale=C"])
    (cluster / "initdb.txt").write_text(init.stdout + init.stderr)
    # On Windows daemon children can retain PIPE handles; use a real log file.
    with (cluster / "startup.txt").open("w") as output:
        startup = subprocess.run([str(pg_ctl), "-D", str(cluster / "data"), "-l", str(cluster / "server.log"),
            "-o", f"-h 127.0.0.1 -p {port} -F", "-w", "start"], stdout=output, stderr=subprocess.STDOUT)
    if startup.returncode:
        raise RuntimeError("Disposable PostgreSQL startup failed.")
    started = True
    connection = psycopg2.connect(host="127.0.0.1", port=port, user="auth_phase5_test", dbname="postgres")
    try:
        connection.autocommit = True
        with connection.cursor() as cursor:
            cursor.execute("CREATE DATABASE auth_phase5")
            cursor.execute("SHOW server_version")
            version = cursor.fetchone()[0]
    finally:
        connection.close()
    url = f"postgresql://auth_phase5_test@127.0.0.1:{port}/auth_phase5"
    env = {**os.environ, "DATABASE_URL": url, "DJANGO_DEBUG": "true", "EMAIL_PROVIDER": "DJANGO",
           "PYTHON_DOTENV_DISABLED": "1",
           "RENDER": "false", "DJANGO_SECRET_KEY": "auth-pg-only-synthetic-signing-key-never-use-in-production-2026",
           "BREVO_API_KEY": "", "BREVO_LIVE_ENABLED": "false", "WEB_PUSH_VAPID_PUBLIC_KEY": "", "WEB_PUSH_VAPID_PRIVATE_KEY": "",
           "AUTH_EMAIL_ENABLED": "false", "DJANGO_MEDIA_ROOT": str(cluster / "media"),
           "AUTH_QA_POSTGRES_URL": url, "AUTH_QA_CLUSTER_DIR": str(cluster), "AUTH_QA_RUN_NONCE": nonce}
    print(json.dumps({"postgres_version": version, "loopback_port": port, "cluster": str(cluster), "existing_service_used": False}), flush=True)
    if not args.skip_migration_rehearsal:
        with (cluster / "migrations.txt").open("w") as output:
            migrated = subprocess.run([sys.executable, "manage.py", "migrate", "--noinput"], cwd=backend, env=env, stdout=output, stderr=subprocess.STDOUT)
        if migrated.returncode:
            raise RuntimeError("Disposable PostgreSQL migration rehearsal failed.")
        print("PASS full PostgreSQL migration rehearsal", flush=True)
    result = subprocess.run([sys.executable, "qa/auth_email_tests.py", *args.labels], cwd=backend, env=env)
    raise SystemExit(result.returncode)
finally:
    if started:
        stopped = subprocess.run([str(pg_ctl), "-D", str(cluster / "data"), "-m", "fast", "-w", "stop"], capture_output=True)
        print("Disposable PostgreSQL stopped." if stopped.returncode == 0 else "BLOCKED: disposable PostgreSQL needs manual stop.", flush=True)
