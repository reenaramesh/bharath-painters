"""Bounded contractor navigation smoke using a disposable SQLite snapshot only.

Existing GET handlers may write to the copy. No browser write methods are sent,
and the source database is opened with mode=ro and query_only for its backup.
Tokens stay in process/browser memory; evidence excludes API response bodies.
"""
import argparse
import hashlib
import json
import logging
import os
from pathlib import Path
import re
import sqlite3
import sys
import tempfile
from threading import Thread
from urllib.error import HTTPError
from urllib.parse import parse_qs, urlsplit
from urllib.request import Request, urlopen
from wsgiref.simple_server import WSGIRequestHandler, make_server

ROOT = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--focused", action="store_true", help="Invoice date filter and saved calculator follow-up only")
parser.add_argument("--assert-locked", action="store_true", help="Assert locked record badge and disabled mutation controls")
parser.add_argument("--employee-sections", action="store_true", help="Read wages, bonus and leave section views without writes")
parser.add_argument("--artifact", default="locked-red", help="Artifact subdirectory for locked regression")
args = parser.parse_args()
OUT = ROOT / "output/application-audit/sqlite-browser"
if args.focused:
    OUT = OUT / "focused"
if args.employee_sections:
    OUT = OUT / "employee-sections"
if args.assert_locked:
    if not re.fullmatch(r"[a-zA-Z0-9_-]+", args.artifact):
        parser.error("artifact must be a simple directory name")
    OUT = ROOT / "output/application-audit/sqlite-browser" / args.artifact
OUT.mkdir(parents=True, exist_ok=True)
SOURCE = ROOT / "backend/db.sqlite3"
source_hash = hashlib.sha256(SOURCE.read_bytes()).hexdigest()
fd, name = tempfile.mkstemp(prefix="navigation-copy-", suffix=".sqlite3", dir=OUT)
os.close(fd)
SNAPSHOT = Path(name)
with sqlite3.connect(SOURCE.resolve().as_uri() + "?mode=ro", uri=True) as source:
    source.execute("PRAGMA query_only=ON")
    with sqlite3.connect(SNAPSHOT) as snapshot:
        source.backup(snapshot)
snapshot_hash = hashlib.sha256(SNAPSHOT.read_bytes()).hexdigest()
employee_source_paths = ["frontend/src/pages/InHouseApplicators.jsx", "frontend/src/components/EmployeePayrollWorkspace.jsx", "backend/jobs/views.py"]
employee_source_before = {path: hashlib.sha256((ROOT / path).read_bytes()).hexdigest() if (ROOT / path).exists() else None for path in employee_source_paths} if args.employee_sections else {}
sys.path.insert(0, str(ROOT / "backend"))
os.environ["DJANGO_SETTINGS_MODULE"] = "config.settings"
from django.conf import settings

settings.DATABASES = {"default": {"ENGINE": "django.db.backends.sqlite3",
    "NAME": SNAPSHOT.resolve().as_uri() + "?mode=rw", "OPTIONS": {"uri": True}}}
settings.MEDIA_ROOT = tempfile.mkdtemp(prefix="media-", dir=OUT)
settings.ALLOWED_HOSTS = ["localhost", "127.0.0.1"]
settings.DEBUG = False
settings.EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"
settings.CACHES = {"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}}
import django

django.setup()
logging.disable(logging.CRITICAL)
from django.db import connections
from accounts.models import BharathUser
from quotations.models import Property
from rest_framework_simplejwt.tokens import AccessToken
from django.core.wsgi import get_wsgi_application
from playwright.sync_api import sync_playwright

owner_id = Property.objects.filter(pk=59).values_list("contractor_id", flat=True).get()
owner = BharathUser.objects.get(pk=owner_id)
assert owner.role == "CONTRACTOR", "Selected property owner must be a contractor"
user = {"id": owner.pk, "role": owner.role, "is_verified": owner.is_verified,
        "preferred_language": "en", "first_name": owner.first_name}
token = str(AccessToken.for_user(owner))
application = get_wsgi_application()


def get_only_application(environ, start_response):
    if environ["REQUEST_METHOD"] not in {"GET", "HEAD", "OPTIONS"}:
        start_response("405 Method Not Allowed", [("Content-Type", "application/json")])
        return [b'{"detail":"Navigation verification accepts read methods only."}']
    return application(environ, start_response)


class QuietHandler(WSGIRequestHandler):
    def log_message(self, *args):
        pass


server = make_server("127.0.0.1", 0, get_only_application, handler_class=QuietHandler)
thread = Thread(target=server.serve_forever, daemon=True)
thread.start()
result = {"scope": "Contractor route navigation smoke; no write workflows or broad role-permission conclusions.",
          "source_opened_readonly": True, "snapshot_writable": True,
          "snapshot": SNAPSHOT.name, "pages": [], "blocked_write_requests": [],
          "blocked_external_requests": []}
current = None
state_pattern = re.compile(
    r"(?:could not (?:be )?load(?:ed)?[^.\n]{0,60}|failed to load[^.\n]{0,60}|"
    r"something went wrong|temporarily unavailable|no (?:area calculations|customers|"
    r"properties|quotations|invoices|work schedules|work orders|employees|jobs|bookings)"
    r"[^.\n]{0,45})", re.I)

try:
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        context = browser.new_context(viewport={"width": 390, "height": 900},
                                      service_workers="block", reduced_motion="reduce")
        context.add_init_script("localStorage.setItem('bharath_user',JSON.stringify(%s));localStorage.setItem('bharath_access',%s);" % (json.dumps(user), json.dumps(token)))

        def proxy(route):
            request = route.request
            parsed = urlsplit(request.url)
            if request.method not in {"GET", "HEAD", "OPTIONS"}:
                result["blocked_write_requests"].append({"page": current["path"], "method": request.method, "path": parsed.path})
                return route.fulfill(status=405, json={"detail": "Read navigation check blocked mutation"})
            if parsed.hostname not in {"localhost", "127.0.0.1"}:
                result["blocked_external_requests"].append({"host": parsed.hostname, "path": parsed.path})
                return route.fulfill(status=200, body="")
            if not parsed.path.startswith("/api/"):
                return route.continue_()
            target = f"http://127.0.0.1:{server.server_port}" + parsed.path
            if parsed.query:
                target += "?" + parsed.query
            headers = {k: v for k, v in request.headers.items() if k.lower() not in {"host", "content-length"}}
            try:
                response = urlopen(Request(target, headers=headers, method=request.method), timeout=20)
            except HTTPError as error:
                response = error
            except Exception as error:
                current["transport_errors"].append({"path": parsed.path, "type": type(error).__name__})
                return route.fulfill(status=502, json={"detail": "Verification transport failed"})
            with response:
                body = response.read()
                status = response.status
                headers = {k: v for k, v in response.headers.items() if k.lower() not in {"content-length", "transfer-encoding", "connection"}}
            current["api"].append({"path": parsed.path, "status": status})
            if args.employee_sections:
                current["api"][-1]["query_parameter_keys"] = sorted(parse_qs(parsed.query, keep_blank_values=True))
            if status == 200 and parsed.path.startswith("/api/quotations/"):
                try:
                    payload = json.loads(body)
                    if parsed.path == "/api/quotations/properties/59/":
                        current["property_measurement_editing_available"] = payload.get("measurement_editing_available")
                    if re.fullmatch(r"/api/quotations/measurement-records/\d+/", parsed.path):
                        current["measurement_record_state"] = {"status": payload.get("status"), "submitted": bool(payload.get("submitted_at"))}
                    if parsed.path in {"/api/quotations/properties/59/rooms/", "/api/quotations/properties/59/measurements/", "/api/quotations/properties/59/measurement-records/", "/api/quotations/invoices/"}:
                        values = payload if isinstance(payload, list) else payload.get("results", [])
                        current.setdefault("api_record_counts", {})[parsed.path] = len(values)
                except (ValueError, AttributeError):
                    pass
            route.fulfill(status=status, body=body, headers=headers)

        context.route("**/*", proxy)
        page = context.new_page()
        page.on("pageerror", lambda error: current["page_errors"].append(str(error)))
        routes = ["/dashboard", "/customers", "/properties", "/properties/59",
                  "/quotations", "/work-schedules", "/work-reschedules", "/tasks",
                  "/in-house-applicators", "/in-house-earnings", "/applicator-team",
                  "/applicator-bookings", "/jobs", "/job-activity", "/invoices",
                  "/contractor-revenue", "/contractor-network", "/subcontract-work-orders",
                  "/completed-projects", "/painter-contacts", "/opportunities", "/settings",
                  "/settings?tab=trade", "/account-security"]
        if args.focused:
            routes = ["/invoices", "/properties/59"]
        if args.assert_locked:
            routes = ["/properties/59"]
        if args.employee_sections:
            routes = ["/in-house-applicators?section=" + section for section in ["wages", "bonus", "leaves"]]

        def inspect(path, width=390, click=None):
            global current
            current = {"path": path, "width": width, "api": [], "page_errors": [],
                       "transport_errors": [], "navigation_error": None}
            result["pages"].append(current)
            page.set_viewport_size({"width": width, "height": 900})
            try:
                if click:
                    click()
                else:
                    page.goto("http://localhost:5173" + path, wait_until="domcontentloaded", timeout=30000)
                page.get_by_role("heading").first.wait_for(state="visible", timeout=25000)
                if "/measurements" in path:
                    page.get_by_role("heading", name="Measurements", exact=True).wait_for(state="visible", timeout=25000)
                    page.get_by_text(re.compile(r"\d+ rooms · \d+ surfaces · \d+ deductions"), exact=True).wait_for(state="visible", timeout=25000)
                page.wait_for_load_state("networkidle", timeout=25000)
                current["landed_path"] = urlsplit(page.url).path
                current["heading_count"] = page.get_by_role("heading").count()
                body_text = page.locator("body").inner_text()
                # Store fixed matches only, not surrounding customer/person details.
                current["visible_states"] = sorted(set(match.group(0) for match in state_pattern.finditer(body_text)))
                current["body_has_content"] = len(body_text.strip()) > 80
                invoice_count = re.search(r"(\d+) invoices? matching your filters", body_text)
                if invoice_count:
                    current["visible_invoice_count"] = int(invoice_count.group(1))
                measurement_totals = re.search(r"(\d+) rooms [·.] (\d+) surfaces [·.] (\d+) deductions", body_text)
                if measurement_totals:
                    current["visible_measurement_totals"] = dict(zip(["rooms", "surfaces", "deductions"], map(int, measurement_totals.groups())))
                current["horizontal_overflow"] = page.evaluate("document.documentElement.scrollWidth > innerWidth + 1")
                if args.employee_sections:
                    current["visible_headings"] = page.get_by_role("heading").all_text_contents()
                    current["rendered_table_columns"] = page.get_by_role("columnheader").all_text_contents()
                    current["viewport_table_columns"] = page.get_by_role("columnheader").evaluate_all("els => els.filter(el => {const r=el.getBoundingClientRect();return r.right>0 && r.left<innerWidth && r.bottom>0 && r.top<innerHeight}).map(el=>el.innerText)")
                    current["employee_selector_handoff_visible"] = "Select an employee to " in body_text
            except Exception as error:
                current["navigation_error"] = type(error).__name__ + ": " + str(error).split("Call log:")[0][:220]
            filename = f"{len(result['pages']):02d}-" + re.sub(r"[^a-zA-Z0-9]+", "-", path).strip("-") + f"-{width}.png"
            page.screenshot(path=str(OUT / filename), full_page=True, animations="disabled", caret="hide")
            current["screenshot"] = filename
            print(json.dumps({"path": path, "width": width, "api_500": sum(item["status"] >= 500 for item in current["api"]),
                              "page_errors": len(current["page_errors"]), "navigation_error": current["navigation_error"]}), flush=True)

        for path in routes:
            inspect(path)
            if args.employee_sections:
                inspect(path, width=360)
                inspect(path, width=430)
                inspect(path, width=1440)
            if args.focused and path == "/invoices":
                inspect("/invoices?check=all-dates", click=lambda: page.get_by_role("combobox").first.select_option("ALL"))
        if args.employee_sections:
            page.set_viewport_size({"width": 390, "height": 900})
            page.goto("http://localhost:5173/in-house-applicators?section=wages", wait_until="domcontentloaded")
            page.get_by_role("table", name="Monthly wage register").wait_for(state="visible")
            page.get_by_label("Month and year").fill("2026-09")
            page.wait_for_url(re.compile(r"month=2026-09"))
            page.wait_for_load_state("networkidle")
            first_employee = page.locator(".employee-payroll-register tbody a").first
            first_employee.wait_for(state="visible")
            assert "section=wages&month=2026-09" in first_employee.get_attribute("href")
            table_scroll = page.locator(".employee-payroll-register")
            scroll_max = table_scroll.evaluate("element => element.scrollWidth - element.clientWidth")
            assert scroll_max > 0, "Payroll table must be horizontally scrollable on mobile"
            table_scroll.evaluate("element => { element.scrollLeft = element.scrollWidth; }")
            assert table_scroll.evaluate("element => element.scrollLeft > 0")
            page.screenshot(path=str(OUT / "wages-390-scrolled.png"), full_page=True, animations="disabled")
            result["employee_payroll_interaction"] = {"month_filter": True, "detail_link_preserves_month": True, "mobile_table_scroll": True}
        if not args.employee_sections:
            inspect("/properties/59", width=1440)
        saved = page.get_by_role("link", name="View", exact=True)
        result["saved_measurement_links"] = 0 if args.employee_sections else saved.count()
        if result["saved_measurement_links"]:
            saved_path = saved.first.get_attribute("href")
            inspect(saved_path, click=lambda: saved.first.click())
            if args.assert_locked:
                expected_submit_disabled = current["measurement_record_state"]["submitted"] or current["property_measurement_editing_available"] is False
                result["locked_assertions"] = {
                    "locked_badge_visible": page.locator(".measurement-title-row .bp-badge").filter(has_text=re.compile(r"^Locked$", re.I)).is_visible(),
                    "submit_matches_policy": page.get_by_role("button", name=re.compile(r"^(Submit|Submitted|Locked)$")).is_disabled() == expected_submit_disabled,
                    "add_room_disabled": page.get_by_role("button", name="Add Room", exact=True).is_disabled(),
                }
                assert all(result["locked_assertions"].values()), result["locked_assertions"]
                result["locked_responsive"] = []
                for width in [360, 390, 430, 768, 1440]:
                    page.set_viewport_size({"width": width, "height": 900})
                    responsive = {
                        "width": width,
                        "locked_badge_visible": page.locator(".measurement-title-row .bp-badge").filter(has_text=re.compile(r"^Locked$", re.I)).is_visible(),
                        "submit_matches_policy": page.get_by_role("button", name=re.compile(r"^(Submit|Submitted|Locked)$")).is_disabled() == expected_submit_disabled,
                        "add_room_disabled": all(button.is_disabled() for button in page.get_by_role("button", name="Add Room", exact=True).all()),
                        "pdf_enabled": page.get_by_role("button", name="View PDF", exact=True).is_enabled(),
                        "new_quotation_visible": page.get_by_role("link", name="New quotation", exact=True).is_visible(),
                        "no_horizontal_overflow": page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1"),
                    }
                    result["locked_responsive"].append(responsive)
                    page.screenshot(path=str(OUT / f"locked-calculator-{width}.png"), full_page=True, animations="disabled")
                    assert all(value for key, value in responsive.items() if key != "width"), responsive
                page.set_viewport_size({"width": 390, "height": 900})
                page.locator("summary[aria-label^='Actions for']").first.click()
                result["locked_room_menu_assertions"] = {
                    "edit_disabled": page.get_by_role("button", name="Edit", exact=True).is_disabled(),
                    "delete_disabled": page.get_by_role("button", name="Delete", exact=True).is_disabled(),
                    "view_enabled": page.get_by_role("button", name="View", exact=True).is_enabled(),
                }
                assert all(result["locked_room_menu_assertions"].values()), result["locked_room_menu_assertions"]
                page.get_by_role("button", name="View", exact=True).click()
                page.get_by_role("dialog").wait_for(state="visible")
                page.get_by_role("button", name=re.compile(r"^(View|Edit) Measurements$")).click()
                page.get_by_role("button", name="Change Room", exact=True).wait_for(state="visible")
                result["locked_room_assertions"] = {
                    "change_room_disabled": page.get_by_role("button", name="Change Room", exact=True).is_disabled(),
                    "surfaces_fieldset_disabled": page.locator("fieldset:visible").get_attribute("disabled") is not None,
                    "surfaces_buttons_disabled": all(button.is_disabled() for button in page.locator("fieldset:visible").get_by_role("button").all()),
                }
                page.screenshot(path=str(OUT / "locked-room-surfaces.png"), full_page=True, animations="disabled")
                page.get_by_role("button", name="Deduct / Add", exact=True).click()
                result["locked_room_assertions"]["deductions_fieldset_disabled"] = page.locator("fieldset:visible").get_attribute("disabled") is not None
                result["locked_room_assertions"]["add_deduction_disabled"] = page.get_by_role("button", name="Add item", exact=True).is_disabled()
                page.screenshot(path=str(OUT / "locked-room-deductions.png"), full_page=True, animations="disabled")
                result["locked_room_assertions"]["summary_enabled"] = page.get_by_role("button", name="Summary", exact=True).is_enabled()
                page.get_by_role("button", name="Summary", exact=True).click()
                page.get_by_text("Total gross area", exact=True).wait_for(state="visible")
                result["locked_room_assertions"]["summary_readable"] = page.locator("fieldset:visible").count() == 0 and page.get_by_text("Total gross area", exact=True).is_visible()
                page.screenshot(path=str(OUT / "locked-room-summary.png"), full_page=True, animations="disabled")
                assert all(result["locked_room_assertions"].values()), result["locked_room_assertions"]
            if args.focused:
                inspect(saved_path + "&check=summary", click=lambda: page.get_by_role("button", name="Summary", exact=True).click())
                current["summary_table_visible"] = page.get_by_role("region", name="Measurements for all rooms and surfaces", exact=True).is_visible()
                current["summary_table_rows"] = page.get_by_role("region", name="Measurements for all rooms and surfaces", exact=True).get_by_role("row").count()
        context.close()
        browser.close()
finally:
    server.shutdown()
    server.server_close()
    thread.join(timeout=10)
    connections.close_all()
    result.update(source_changed_during_check=hashlib.sha256(SOURCE.read_bytes()).hexdigest() != source_hash,
                  snapshot_changed_during_check=hashlib.sha256(SNAPSHOT.read_bytes()).hexdigest() != snapshot_hash)
    if args.employee_sections:
        result["employee_source_files"] = {path: {"sha256_before": before, "sha256_after": hashlib.sha256((ROOT / path).read_bytes()).hexdigest() if (ROOT / path).exists() else None} for path, before in employee_source_before.items()}
    result["summary"] = {"pages": len(result["pages"]),
        "page_errors": sum(len(p["page_errors"]) for p in result["pages"]),
        "api_500": sum(sum(i["status"] >= 500 for i in p["api"]) for p in result["pages"]),
        "navigation_errors": sum(bool(p["navigation_error"]) for p in result["pages"]),
        "blocked_write_requests": len(result["blocked_write_requests"])}
    (OUT / "results.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps(result["summary"]), flush=True)
