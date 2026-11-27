"""Real employee OT journey using owned Vite, LiveServer and disposable PostgreSQL.
Run backend/.qa-venv/Scripts/python.exe qa/employee_overtime_check.py --test __main__.EmployeeOvertimeBrowserTests
"""
import importlib.util
import json
import os
from pathlib import Path
import re
import sys
from decimal import Decimal

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "output/employee-overtime/hourly"
OUT.mkdir(parents=True, exist_ok=True)
connection = json.loads((ROOT / "output/application-audit/postgres-connection.json").read_text())
assert str(connection["port"]) == "62691", "Only owned audit PostgreSQL is authorized"
os.environ["DATABASE_URL"] = connection["url"]
os.environ["DJANGO_SETTINGS_MODULE"] = "config.settings"
sys.path.insert(0, str(ROOT / "backend"))
import django
django.setup()
from django.test import LiveServerTestCase
from playwright.sync_api import sync_playwright, expect
from qa.application_audit_workflows import WorkflowFixtures
from jobs.models import ApplicatorAttendance, ApplicatorLedgerEntry

expect.set_options(timeout=20000)
spec = importlib.util.spec_from_file_location("browser_helpers", ROOT / "qa/application_audit_browser_workflows.py")
helpers = importlib.util.module_from_spec(spec)
spec.loader.exec_module(helpers)
helpers.OUT = OUT

class EmployeeOvertimeBrowserTests(WorkflowFixtures, LiveServerTestCase):
    frontend = "http://127.0.0.1:5187"
    host = "127.0.0.1"
    make_context = helpers.RealBrowserWorkflowTests.make_context
    login = helpers.RealBrowserWorkflowTests.login

    def setUp(self):
        WorkflowFixtures.setUp(self)
        self.painter.first_name = "Overtime Browser"
        self.painter.last_name = "Employee"
        self.painter.save(update_fields=["first_name", "last_name"])
        # A pending fixture is needed because painter check-in deliberately clears OT,
        # whereas contractor recording auto-approves. Actual approval occurs in React.
        self.attendance = ApplicatorAttendance.objects.create(membership=self.member,
            date=self.today, status="PRESENT", approval_status="PENDING", overtime_hours=4,
            note="Disposable employee OT approval fixture")

    def go(self, page, path):
        page.goto(self.frontend + path)
        page.wait_for_load_state("networkidle")

    def capture(self, page, result, name):
        for width in [360, 390, 430, 768, 1440]:
            page.set_viewport_size({"width": width, "height": 1000})
            page.evaluate("window.scrollTo(0, 0)")
            self.assertLessEqual(page.evaluate("document.documentElement.scrollWidth"), width + 1)
            path = OUT / f"{name}-{width}.png"
            page.screenshot(path=str(path), full_page=True, animations="disabled", caret="hide")
            result["screenshots"].append(path.name)
            if "summary" in name or "register" in name:
                page.locator(".employee-payroll-summary, .employee-payroll-register").evaluate_all("items => items.forEach(e => e.scrollLeft = e.scrollWidth)")
                path = OUT / f"{name}-totals-{width}.png"
                page.screenshot(path=str(path), full_page=True, animations="disabled", caret="hide")
                result["screenshots"].append(path.name)
        page.set_viewport_size({"width": 390, "height": 844})

    def ledger(self):
        return list(ApplicatorLedgerEntry.objects.filter(membership=self.member).order_by("id").values(
            "id", "entry_type", "amount", "source_attendance_id", "source_overtime_attendance_id", "source_attendance_adjustment_id", "attendance_component"))

    def assert_summary(self, page, hours, ot, total):
        table = page.get_by_role("table", name="Monthly employee wage summary", exact=True)
        cells = table.locator("tbody tr").get_by_role("cell")
        expect(cells.nth(3)).to_have_text("₹500")
        expect(cells.nth(4)).to_have_text(f"{hours} hrs")
        expect(cells.nth(5)).to_have_text(f"₹{ot}")
        expect(cells.nth(8)).to_have_text(f"₹{total}")

    def test_overtime_settings_approval_snapshot_correction_and_register(self):
        result = {"steps": [], "api": [], "payment_requests": [], "screenshots": [], "page_errors": [], "blocked_external": [], "intentional_failures": [], "status": "running"}
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(headless=True)
            context = self.make_context(browser, result)
            page = context.new_page()
            page.on("pageerror", lambda error: result["page_errors"].append(str(error)))
            try:
                self.login(page, self.contractor)
                self.go(page, "/in-house-applicators")
                page.get_by_role("navigation", name="Employee quick actions").get_by_role("link", name="Wages", exact=True).click()
                page.get_by_role("table", name="Monthly wage register", exact=True).get_by_role("link", name="Overtime Browser Employee", exact=True).click()
                settings = page.get_by_role("region", name="Overtime wages", exact=True)
                wage = settings.get_by_label("OT pay per hour (₹)", exact=True)
                expect(wage).to_be_visible()
                wage.fill("100")
                expect(settings.locator('[name="overtime_day_hours"], [name="overtime_day_wage"]')).to_have_count(0)
                expect(settings).not_to_contain_text("per day")
                expect(settings).to_contain_text("₹100.00 per hour")
                expect(settings).to_contain_text("4 approved OT hours = ₹400.00")
                failure = {"once": False}
                def transient(route):
                    if route.request.method == "PATCH" and not failure["once"]:
                        failure["once"] = True
                        result["intentional_failures"].append({"method":"PATCH", "status":503, "path":"overtime-settings"})
                        route.fulfill(status=503, json={"detail":"Overtime settings temporarily unavailable. Retry saving."})
                    else:
                        route.fallback()
                context.route(f"**/in-house-applicators/{self.member.pk}/overtime-settings/", transient)
                settings.get_by_role("button", name="Save overtime settings", exact=True).click()
                expect(settings.get_by_role("alert")).to_contain_text("temporarily unavailable")
                expect(wage).to_have_value("100")
                expect(settings.get_by_label("Effective date", exact=True)).to_have_value(str(self.today))
                wage.focus()
                expect(wage).to_be_focused()
                self.assertGreaterEqual(wage.evaluate("e => e.getBoundingClientRect().height"), 44)
                self.capture(page, result, "settings-retry")
                with page.expect_response(lambda r: r.request.method == "PATCH" and r.url.endswith("/overtime-settings/") and r.status == 200) as saved:
                    settings.get_by_role("button", name="Save overtime settings", exact=True).click()
                self.assertEqual(saved.value.request.post_data_json['overtime_rate_per_hour'], '100')
                self.assertNotIn('overtime_day_wage', saved.value.request.post_data_json)
                expect(settings.get_by_role("status")).to_contain_text("Overtime settings saved")
                result["steps"].append("Employees > Wages > employee; 100 per hour previews 100 per hour and 400 for 4 hours; injected PATCH 503 retains input/date; real retry succeeds; no day or divisor controls and focused mobile input usable")
                self.go(page, f"/in-house-applicators/{self.member.pk}?section=attendance")
                page.get_by_role("button", name="Approve earning", exact=True).click()
                expect(page.get_by_role("status").filter(has_text="Attendance approved.")).to_be_visible()
                rows = helpers.db_read(self.ledger)
                self.assertEqual([(r["entry_type"],r["amount"]) for r in rows], [("EARNING",Decimal("500")),("OVERTIME",Decimal("400"))])
                self.assertEqual(rows[0]["source_attendance_id"], self.attendance.pk)
                self.assertIsNone(rows[0]["source_overtime_attendance_id"])
                self.assertEqual(rows[1]["source_overtime_attendance_id"], self.attendance.pk)
                self.assertIsNone(rows[1]["source_attendance_id"])
                retry = helpers.db_read(lambda: self.api(self.contractor, "in-house-attendance-review", {"decision":"APPROVED"}, args=(self.member.pk,self.attendance.pk)))
                self.assertEqual(helpers.db_read(self.ledger), rows)
                self.go(page, f"/in-house-applicators/{self.member.pk}?section=wages")
                self.assert_summary(page, 4, 400, 900)
                page.get_by_role("button", name="Year", exact=True).click()
                year_total = page.get_by_role("table", name=re.compile("Yearly employee wage summary")).locator("tfoot tr")
                expect(year_total).to_contain_text("₹900")
                page.get_by_role("button", name="Month", exact=True).click()
                self.capture(page, result, "approved-summary")
                settings = page.get_by_role("region", name="Overtime wages", exact=True)
                settings.get_by_label("OT pay per hour (₹)", exact=True).fill("200")
                settings.get_by_role("button", name="Save overtime settings", exact=True).click()
                expect(settings.get_by_role("status")).to_contain_text("Overtime settings saved")
                self.assert_summary(page, 4, 400, 900)
                self.assertEqual(helpers.db_read(self.ledger), rows)
                self.go(page, "/in-house-applicators?section=wages")
                row = page.get_by_role("table", name="Monthly wage register", exact=True).get_by_role("row").filter(has_text="Overtime Browser Employee")
                cells = row.locator("td")
                expect(cells.nth(5)).to_have_text("₹500")
                expect(cells.nth(6)).to_have_text("4 hrs")
                expect(cells.nth(7)).to_have_text("₹400")
                expect(cells.nth(8)).to_have_text("₹900")
                self.capture(page, result, "approved-register")
                result["steps"].append("Actual React approval posts separate base 500 and OT 400 sources; repeated canonical API approval creates no duplicate; monthly/year summary and wage register show 4 hours/400 OT/900 gross; hourly rate 200 change preserves approved 100/hour snapshot")
                self.go(page, f"/in-house-applicators/{self.member.pk}?section=attendance")
                page.get_by_label("Overtime hours", exact=True).fill("2")
                page.get_by_role("button", name="Update day", exact=True).click()
                expect(page.get_by_role("status").filter(has_text="Attendance saved for 1 day.")).to_be_visible()
                corrected = helpers.db_read(self.ledger)
                self.assertEqual(corrected[:2], rows)
                self.assertEqual(len(corrected), 3)
                self.assertEqual((corrected[2]["entry_type"],corrected[2]["amount"],corrected[2]["attendance_component"],corrected[2]["source_attendance_adjustment_id"]), ("CREDIT_ADJUSTMENT", Decimal("200"),"OVERTIME", self.attendance.pk))
                self.go(page, f"/in-house-applicators/{self.member.pk}?section=wages")
                self.assert_summary(page, 2, 200, 700)
                self.capture(page, result, "corrected-summary")
                result["steps"].append("Actual UI correction to 2 hours retains original 400 posting and appends one OVERTIME credit 200; saved historical rate yields net OT200 and total700")
                self.assertEqual(result["page_errors"], [])
                self.assertEqual(result["blocked_external"], [])
                self.assertEqual([r for r in result["api"] if r["status"] >= 400], [])
                self.assertTrue(any(r["method"] == "PATCH" and r["path"].endswith("/overtime-settings/") and r["status"] == 200 for r in result["api"]))
                result["status"] = "passed"
            except BaseException:
                result["status"] = "failed"
                (OUT / "failure-dom.txt").write_text(page.locator("body").inner_text(), encoding="utf-8")
                page.screenshot(path=str(OUT / "failure.png"), full_page=True)
                raise
            finally:
                (OUT / "browser-result.json").write_text(json.dumps(result,indent=2),encoding="utf-8")
                context.close()
                browser.close()

if __name__ == "__main__":
    raise SystemExit(helpers.run())
