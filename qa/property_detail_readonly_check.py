"""Property 59 UI regression against real Django APIs with enforced read-only SQLite."""
import hashlib
import argparse
import json
import os
from pathlib import Path
import sqlite3
import sys
import tempfile
from threading import Thread
from urllib.error import HTTPError
from urllib.parse import urlsplit, parse_qs
from urllib.request import Request, urlopen
from wsgiref.simple_server import WSGIRequestHandler, make_server

ROOT = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--simulate-measurement-failure", action="store_true")
args = parser.parse_args()
artifact = "property-59-unavailable-browser" if args.simulate_measurement_failure else "property-59-saved-browser"
OUT = ROOT / "output/application-audit"
SOURCE_DB = ROOT / "backend/db.sqlite3"
source_before = hashlib.sha256(SOURCE_DB.read_bytes()).hexdigest()
snapshot_fd, snapshot_name = tempfile.mkstemp(prefix="property-readonly-snapshot-", suffix=".sqlite3", dir=OUT)
os.close(snapshot_fd)
DB = Path(snapshot_name)
with sqlite3.connect(SOURCE_DB.resolve().as_uri() + "?mode=ro", uri=True) as source:
    source.execute("PRAGMA query_only=ON")
    with sqlite3.connect(DB) as snapshot:
        source.backup(snapshot)
before = hashlib.sha256(DB.read_bytes()).hexdigest()
with sqlite3.connect(DB.resolve().as_uri() + "?mode=ro", uri=True) as db:
    db.execute("PRAGMA query_only=ON")
    owner_id = db.execute("SELECT contractor_id FROM quotations_property WHERE id=59").fetchone()[0]

sys.path.insert(0, str(ROOT / "backend"))
os.environ["DJANGO_SETTINGS_MODULE"] = "config.settings"
from django.conf import settings
settings.DATABASES = {"default": {"ENGINE": "django.db.backends.sqlite3",
    "NAME": DB.resolve().as_uri() + "?mode=ro", "OPTIONS": {"uri": True}}}
settings.ALLOWED_HOSTS = ["localhost", "127.0.0.1"]
settings.DEBUG = False
import django
django.setup()
from django.db import connections
from django.db.backends.signals import connection_created


def enforce_readonly(sender, connection, **kwargs):
    with connection.cursor() as cursor:
        cursor.execute("PRAGMA query_only=ON")


connection_created.connect(enforce_readonly, weak=False)
from accounts.models import BharathUser
from rest_framework_simplejwt.tokens import AccessToken
from django.core.wsgi import get_wsgi_application
from playwright.sync_api import sync_playwright, expect

owner = BharathUser.objects.get(pk=owner_id)
user = {"id": owner.pk, "role": owner.role, "is_verified": owner.is_verified,
        "preferred_language": "en", "first_name": owner.first_name}
token = str(AccessToken.for_user(owner))
application = get_wsgi_application()


def readonly_application(environ, start_response):
    if environ["REQUEST_METHOD"] not in {"GET", "HEAD", "OPTIONS"}:
        start_response("405 Method Not Allowed", [("Content-Type", "application/json")])
        return [b'{"detail":"Read-only verification server."}']
    return application(environ, start_response)


class QuietHandler(WSGIRequestHandler):
    def log_message(self, *args):
        pass


server = make_server("127.0.0.1", 0, readonly_application, handler_class=QuietHandler)
thread = Thread(target=server.serve_forever, daemon=True)
thread.start()
result = {"api": [], "page_errors": [], "business_database_readonly": True}
try:
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        context = browser.new_context(viewport={"width": 390, "height": 900})
        context.add_init_script("localStorage.setItem('bharath_user',JSON.stringify(%s));localStorage.setItem('bharath_access',%s);" % (json.dumps(user), json.dumps(token)))

        def proxy(route):
            request = route.request
            parsed = urlsplit(request.url)
            if not parsed.path.startswith("/api/"):
                if parsed.hostname in {"fonts.googleapis.com", "fonts.gstatic.com"}:
                    return route.fulfill(status=200, body="", content_type="text/css")
                return route.continue_()
            if request.method not in {"GET", "HEAD", "OPTIONS"}:
                raise AssertionError("Unexpected write in read-only property verification")
            target = f"http://127.0.0.1:{server.server_port}" + parsed.path
            if parsed.query:
                target += "?" + parsed.query
            headers = {k: v for k, v in request.headers.items() if k.lower() not in {"host", "content-length"}}
            try:
                response = urlopen(Request(target, headers=headers, method=request.method), timeout=15)
            except HTTPError as error:
                response = error
            with response:
                body = response.read()
                status = response.status
                headers = {k: v for k, v in response.headers.items() if k.lower() not in {"content-length", "transfer-encoding", "connection"}}
            result["api"].append({"path": parsed.path, "status": status})
            if args.simulate_measurement_failure and parsed.path in {
                "/api/quotations/properties/59/rooms/", "/api/quotations/properties/59/measurements/",
                "/api/quotations/properties/59/measurement-records/",
            }:
                result["api"][-1]["delivered_status"] = 503
                return route.fulfill(status=503, json={"detail": "Simulated unavailable dependent section"})
            route.fulfill(status=status, body=body, headers=headers)

        context.route("**/*", proxy)
        page = context.new_page()
        page.on("pageerror", lambda error: result["page_errors"].append(str(error)))
        try:
            page.goto("http://localhost:5173/properties/59")
            expect(page.get_by_role("heading", name="Project overview", exact=True)).to_be_visible(timeout=15000)
            expect(page.get_by_role("button", name="Start measurement", exact=True)).to_be_disabled()
            expect(page.get_by_text("No Area Calculations yet. Select Start New to begin.", exact=True)).to_have_count(0)
            if args.simulate_measurement_failure:
                expect(page.get_by_text("Saved Area Calculations could not be loaded.", exact=True)).to_be_visible()
                expect(page.get_by_role("button", name="Retry measurements", exact=True)).to_be_visible()
                result["result"] = "PASS: overview stays available when measurement requests fail"
            else:
                expect(page.get_by_text("Saved Area Calculations could not be loaded.", exact=True)).to_have_count(0)
                expect(page.get_by_text("Saved calculations are available to view. Editing is temporarily unavailable.", exact=True)).to_be_visible()
                expect(page.get_by_role("link", name="View", exact=True).first).to_be_visible()
                assert all(item["status"] == 200 for item in result["api"]
                           if item["path"].startswith("/api/quotations/properties/59/")), result["api"]
                for width in [360, 390, 430, 768, 1440]:
                    page.set_viewport_size({"width": width, "height": 900})
                    assert page.evaluate("document.documentElement.scrollWidth") <= width + 1
                    page.screenshot(path=str(OUT / f"property-59-saved-{width}.png"), full_page=True)
                page.set_viewport_size({"width": 390, "height": 900})
                page.get_by_role("link", name="View", exact=True).first.click()
                expect(page.get_by_text("Saved calculations are available to view. Editing is temporarily unavailable.", exact=True)).to_be_visible()
                expect(page.get_by_text("Area Calculation could not be loaded.", exact=True)).to_have_count(0)
                expect(page.get_by_role("button", name="Add Room", exact=True).first).to_be_disabled()
                record_id = parse_qs(urlsplit(page.url).query)["measurement"][0]
                pdf_url = f"http://127.0.0.1:{server.server_port}/api/quotations/properties/59/measurements/pdf/?measurement={record_id}"
                with urlopen(Request(pdf_url, headers={"Authorization": "Bearer " + token}), timeout=25) as response:
                    pdf = response.read()
                    assert response.status == 200 and pdf.startswith(b"%PDF")
                    result["pdf"] = {"status": response.status, "bytes": len(pdf)}
                result["result"] = "PASS: actual saved calculations and PDF load on legacy schema; viewing works and editing is blocked"
            assert not result["page_errors"], result["page_errors"]
        finally:
            page.screenshot(path=str(OUT / (artifact + ".png")), full_page=True)
            context.close()
            browser.close()
finally:
    server.shutdown()
    server.server_close()
    thread.join(timeout=10)
    connections.close_all()
    after = hashlib.sha256(DB.read_bytes()).hexdigest()
    result.update(sha256_before=before, sha256_after=after, unchanged=before == after,
                  snapshot=DB.name, source_opened_readonly=True,
                  source_changed_during_check=hashlib.sha256(SOURCE_DB.read_bytes()).hexdigest() != source_before)
    (OUT / (artifact + ".json")).write_text(json.dumps(result, indent=2), encoding="utf-8")
    assert before == after, "Read-only test snapshot changed during verification"
