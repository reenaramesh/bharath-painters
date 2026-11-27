"""Isolated audit test runner; never selects the workspace business database."""
import argparse
import json
import os
from pathlib import Path
import secrets
import socket
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "output" / "application-audit"
PG_BIN = Path("C:/Program Files/PostgreSQL/18/bin")


def postgres_start():
    OUT.mkdir(parents=True, exist_ok=True)
    directory = Path(tempfile.mkdtemp(prefix="postgres-", dir=OUT))
    password_file = directory / "initial-password"
    password = secrets.token_urlsafe(30)
    password_file.write_text(password, encoding="utf-8")
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]
    flags = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
    with (OUT / "postgres-init.log").open("w", encoding="utf-8") as log:
        subprocess.run([str(PG_BIN / "initdb.exe"), "-D", str(directory / "data"),
                        "-U", "bharath_audit", "--auth=scram-sha-256",
                        "--pwfile", str(password_file), "--encoding=UTF8", "--locale=C"],
                       stdout=log, stderr=subprocess.STDOUT, check=True, creationflags=flags)
    password_file.unlink()
    subprocess.run([str(PG_BIN / "pg_ctl.exe"), "-D", str(directory / "data"),
                    "-l", str(directory / "server.log"), "-o",
                    f"-h 127.0.0.1 -p {port}", "-w", "start"],
                   check=True, creationflags=flags)
    info = {"directory": str(directory), "port": port,
            "url": f"postgresql://bharath_audit:{password}@127.0.0.1:{port}/postgres"}
    (OUT / "postgres-connection.json").write_text(json.dumps(info), encoding="utf-8")
    print(f"Disposable PostgreSQL listening on loopback port {port}")


def postgres_stop():
    info = json.loads((OUT / "postgres-connection.json").read_text())
    directory = Path(info["directory"]).resolve()
    if not directory.is_relative_to(OUT.resolve()) or not directory.name.startswith("postgres-"):
        raise RuntimeError("Refusing to operate on a non-audit PostgreSQL cluster")
    subprocess.run([str(PG_BIN / "pg_ctl.exe"), "-D", str(directory / "data"),
                    "-w", "stop"], check=True,
                   creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0)


def backend_tests(args):
    # Configure before importing Django or any application module.
    info = json.loads((OUT / "postgres-connection.json").read_text())
    os.environ["DATABASE_URL"] = info["url"]
    os.environ["DJANGO_SETTINGS_MODULE"] = "config.settings"
    sys.path.insert(0, str(ROOT / "backend"))
    import django
    django.setup()
    from django.conf import settings
    from django.core.management import call_command
    from django.test.runner import DiscoverRunner
    assert settings.DATABASES["default"]["HOST"] == "127.0.0.1"
    assert str(settings.DATABASES["default"]["PORT"]) == str(info["port"])
    settings.DATABASES["default"].setdefault("TEST", {})["NAME"] = f"test_bharath_audit_{args.name}"
    settings.MEDIA_ROOT = tempfile.mkdtemp(prefix="media-", dir=OUT)
    settings.DATABASES["default"]["CONN_MAX_AGE"] = 0
    # Production-style template tests need a complete manifest, isolated from
    # the workspace's previously collected static assets.
    settings.STATIC_ROOT = str(OUT / f"static-{args.name}")
    call_command("collectstatic", interactive=False, verbosity=0)
    if not args.normal_hashing:
        settings.PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]
    labels = args.labels or ["accounts", "jobs", "quotations", "outsourcing", "billing", "call_inbox"]
    return DiscoverRunner(verbosity=args.verbosity, interactive=False,
                          keepdb=args.keepdb).run_tests(labels)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["postgres-start", "postgres-stop", "backend"])
    parser.add_argument("labels", nargs="*")
    parser.add_argument("--name", default="full")
    parser.add_argument("--verbosity", type=int, default=1)
    parser.add_argument("--normal-hashing", action="store_true")
    parser.add_argument("--keepdb", action="store_true")
    arguments = parser.parse_args()
    if not arguments.name.replace("_", "").isalnum():
        parser.error("name must contain only letters, numbers, and underscores")
    if arguments.mode == "postgres-start":
        postgres_start()
    elif arguments.mode == "postgres-stop":
        postgres_stop()
    else:
        raise SystemExit(backend_tests(arguments))
