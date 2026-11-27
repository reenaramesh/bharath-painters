"""Employee UI journeys against actual React/Django and disposable PostgreSQL.

Run with backend/.qa-venv/Scripts/python.exe qa/employee_accounts_check.py
--test __main__.EmployeeAccountBrowserTests after the audit cluster is started.
"""
import importlib.util
import json
import os
from pathlib import Path
import re
import sys
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "output/employee-registration"
connection = json.loads((ROOT / "output/application-audit/postgres-connection.json").read_text())
os.environ["DATABASE_URL"] = connection["url"]
os.environ["DJANGO_SETTINGS_MODULE"] = "config.settings"
sys.path.insert(0, str(ROOT / "backend"))
import django
django.setup()

from django.test import LiveServerTestCase
from playwright.sync_api import sync_playwright, expect
from accounts.models import BharathUser, PainterProfile
from jobs.models import ContractorApplicatorTeam
from qa.application_audit_workflows import WorkflowFixtures

# Live Django detail responses can outlast Playwright's five-second assertion
# default while the full workspace is running; still wait for each real state.
expect.set_options(timeout=20000)

spec = importlib.util.spec_from_file_location("browser_helpers", ROOT / "qa/application_audit_browser_workflows.py")
helpers = importlib.util.module_from_spec(spec)
spec.loader.exec_module(helpers)


class EmployeeAccountBrowserTests(WorkflowFixtures, LiveServerTestCase):
    frontend = "http://127.0.0.1:5187"
    host = "127.0.0.1"
    make_context = helpers.RealBrowserWorkflowTests.make_context
    login = helpers.RealBrowserWorkflowTests.login

    def setUp(self):
        WorkflowFixtures.setUp(self)
        # Reserve the free plan's two employee slots for this journey.
        self.member.delete()
        self.registered = BharathUser.objects.create_user(
            mobile="9011802100", first_name="Registered Lookup", last_name="Painter",
            password="Existing-Painter-2026", role="PAINTER", is_verified=True, verification_status="VERIFIED",
        )
        self.registered.refresh_from_db()
        PainterProfile.objects.create(user=self.registered, skills="Interior walls", experience_years=4)
        created = self.api(self.contractor, "contractor-create-applicator", {
            "mobile": "9011802101", "name": "Pending Browser Employee", "skills": "Wall finishing",
            "employment_type": "IN_HOUSE", "trade": "Painter", "job_title": "Applicator",
            "salary_basis": "MONTHLY", "salary_amount": "18000",
        }, status=201)
        self.pending_id = created["member"]["membership_id"]
        self.user_count = BharathUser.objects.count()

    def capture(self, page, result, name):
        for width in [360, 390, 430, 768, 1440]:
            page.set_viewport_size({"width": width, "height": 1000})
            page.evaluate("window.scrollTo(0, 0)")
            self.assertLessEqual(page.evaluate("document.documentElement.scrollWidth"), width + 1)
            path = OUT / f"{name}-{width}.png"
            page.screenshot(path=str(path), full_page=True, animations="disabled", caret="hide")
            result["screenshots"].append(path.name)
        page.set_viewport_size({"width": 390, "height": 844})

    def test_employee_search_link_resend_register_and_compact_layout(self):
        result = {"steps": [], "api": [], "payment_requests": [], "screenshots": [], "page_errors": [], "blocked_external": [], "layout": {}}
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(headless=True)
            context = self.make_context(browser, result)
            context.grant_permissions(["clipboard-read", "clipboard-write"])
            page = context.new_page()
            page.set_default_timeout(10000)
            page.set_default_navigation_timeout(30000)
            page.on("pageerror", lambda error: result["page_errors"].append(str(error)))
            anonymous = None
            try:
                self.login(page, self.contractor)
                page.goto(self.frontend + "/in-house-applicators/new")
                page.wait_for_load_state("networkidle")
                page.get_by_label("Salary / wage", exact=True).fill("24000")
                search_failed = {"recover": False}

                def transient_search(route):
                    if not search_failed["recover"]:
                        route.fulfill(status=503, json={"detail": "Search temporarily unavailable. Please retry."})
                    else:
                        route.fallback()

                context.route("**/in-house-applicators/registered-search/**", transient_search)
                page.get_by_label("Search registered painter", exact=True).fill("Registered Lookup")
                expect(page.get_by_role("alert")).to_contain_text("Search temporarily unavailable")
                search_failed["recover"] = True
                page.get_by_role("button", name="Retry search", exact=True).click()
                page.get_by_role("button", name="Select registered painter Registered Lookup Painter", exact=True).click()
                expect(page.get_by_label("Name", exact=True)).to_have_value("Registered Lookup Painter")
                expect(page.get_by_label("Phone number", exact=True)).to_have_value(self.registered.mobile)
                expect(page.get_by_role("textbox", name="Skills", exact=True)).to_have_value("Interior walls")
                expect(page.get_by_label("Years of experience", exact=True)).to_have_value("4")
                for label in ["Name", "Phone number", "Years of experience"]:
                    self.assertTrue(page.get_by_label(label, exact=True).evaluate("e => e.readOnly"))
                self.assertTrue(page.get_by_role("textbox", name="Skills", exact=True).evaluate("e => e.readOnly"))
                expect(page.get_by_label("Salary / wage", exact=True)).to_have_value("24000")
                page.get_by_role("combobox", name="Service category", exact=True).select_option(label="Painter")
                page.get_by_role("combobox", name="Job title", exact=True).select_option(label="Supervisor")
                self.capture(page, result, "employee-selected-form")
                with page.expect_response(lambda response: response.request.method == "POST" and response.url.endswith("/my-team/create-applicator/")) as saved:
                    page.get_by_role("button", name="Add as employee", exact=True).click()
                self.assertEqual(saved.value.status, 201)
                page.wait_for_url(re.compile(r"/in-house-applicators/\d+$"))
                page.wait_for_load_state("networkidle")
                expect(page.get_by_role("heading", name="Registered Lookup Painter", exact=True, level=1)).to_be_visible()
                expect(page.get_by_role("button", name="Resend activation link", exact=True)).to_have_count(0)

                def linked_state():
                    user = BharathUser.objects.get(pk=self.registered.pk)
                    member = ContractorApplicatorTeam.objects.get(contractor=self.contractor, painter=user)
                    return BharathUser.objects.count(), user.check_password("Existing-Painter-2026"), str(member.salary_amount), member.job_title, user.painter_profile.skills

                self.assertEqual(helpers.db_read(linked_state), (self.user_count, True, "24000.00", "Supervisor", "Interior walls"))
                result["steps"].append("Real search error/retry, account selection and identity prefill; salary retained; existing password/profile and user count preserved after linking")
                page.goto(self.frontend + "/in-house-applicators/new")
                page.get_by_label("Search registered painter", exact=True).fill("Registered Lookup")
                expect(page.get_by_role("link", name="View employee Registered Lookup Painter", exact=True)).to_be_visible()
                expect(page.get_by_role("button", name="Select registered painter Registered Lookup Painter", exact=True)).to_have_count(0)

                page.goto(self.frontend + "/in-house-applicators")
                page.wait_for_load_state("networkidle")
                search = page.get_by_role("searchbox", name="Search employees", exact=True)
                expect(search).to_have_attribute("placeholder", "Name or ID")
                expect(page.get_by_role("columnheader", name="Blood group", exact=True)).to_have_count(0)
                row = page.get_by_role("row").filter(has_text="Pending Browser Employee")
                expect(row.get_by_role("img", name="Unregistered", exact=True)).to_be_visible()
                resend = row.get_by_role("button", name="Resend activation link for Pending Browser Employee", exact=True)
                expect(resend).to_be_visible()
                for icon in [row.get_by_role("img", name="Unregistered", exact=True), resend.locator("span").first]:
                    circle = icon.evaluate("e => {const s=getComputedStyle(e);return {width:e.offsetWidth,height:e.offsetHeight,radius:parseFloat(s.borderRadius)}}")
                    self.assertEqual(circle["width"], circle["height"])
                    self.assertGreaterEqual(circle["radius"], circle["width"] / 2)
                self.assertGreaterEqual(resend.evaluate("e => e.offsetHeight"), 44)
                result["layout"]["search"] = search.evaluate("e => ({font:getComputedStyle(e).fontSize, placeholder:getComputedStyle(e,'::placeholder').fontSize})")
                self.assertEqual(result["layout"]["search"]["placeholder"], "12px")
                id_heading = page.get_by_role("table", name="Employees", exact=True).locator("th").filter(has_text=re.compile(r"^Employee ID$"))
                expect(id_heading).to_be_hidden()
                for width in [360, 390, 430, 768, 1440]:
                    page.set_viewport_size({"width": width, "height": 1000})
                    self.assertEqual(id_heading.is_visible(), width >= 768)
                self.capture(page, result, "employee-directory-compact")
                page.locator(".employee-table-wrap").evaluate("e => e.scrollLeft = e.scrollWidth")
                self.capture(page, result, "employee-directory-status")
                activation_failed = {"once": False}

                def transient_activation(route):
                    if not activation_failed["once"]:
                        activation_failed["once"] = True
                        route.fulfill(status=503, json={"detail": "Activation link temporarily unavailable. Please retry."})
                    else:
                        route.fallback()

                context.route("**/in-house-applicators/*/activation-link/", transient_activation)
                resend.click()
                dialog = page.get_by_role("dialog", name="Employee activation link", exact=True)
                expect(dialog.get_by_role("alert")).to_contain_text("Activation link temporarily unavailable")
                dialog.get_by_role("button", name="Retry", exact=True).click()
                link_input = dialog.get_by_label("Activation link", exact=True)
                expect(link_input).to_have_value(re.compile(r"/employee-activation/"))
                self.assertTrue(dialog.locator(".bp-dialog-body").evaluate("e => e.scrollWidth <= e.clientWidth + 1"))
                activation_url = link_input.input_value()
                dialog.get_by_role("button", name="Copy link", exact=True).click()
                expect(dialog.get_by_role("status")).to_contain_text("Activation link copied")
                self.assertEqual(page.evaluate("navigator.clipboard.readText()"), activation_url)
                self.assertTrue(dialog.get_by_role("link", name="Share on WhatsApp", exact=True).get_attribute("href").startswith("https://wa.me/919011802101?"))
                self.capture(page, result, "employee-activation-dialog")
                dialog.get_by_role("button", name="Generate new link", exact=True).click()
                expect(link_input).to_have_value(re.compile(r"/employee-activation/"))
                page.keyboard.press("Escape")
                expect(dialog).to_have_count(0)
                expect(resend).to_be_focused()

                page.goto(self.frontend + f"/in-house-applicators/{self.pending_id}")
                page.get_by_role("button", name="Resend activation link", exact=True).click()
                dialog = page.get_by_role("dialog", name="Employee activation link", exact=True)
                expect(dialog.get_by_label("Activation link", exact=True)).to_have_value(re.compile(r"/employee-activation/"))
                activation_url = dialog.get_by_label("Activation link", exact=True).input_value()
                dialog.get_by_role("button", name="Done", exact=True).click()
                result["steps"].append("Compact adjacent status/resend icons; mobile ID hidden and desktop ID retained; directory and profile link generation, copy, regenerate, Escape/focus restoration verified; WhatsApp inspected without sending")

                anonymous = self.make_context(browser, result)
                activation = anonymous.new_page()
                activation.on("pageerror", lambda error: result["page_errors"].append(str(error)))
                activation.goto(self.frontend + urlsplit(activation_url).path)
                activation.get_by_label("New password", exact=True).fill("Employee-Browser-2026")
                activation.get_by_label("Confirm password", exact=True).fill("Employee-Browser-2026")
                activation.get_by_role("button", name="Set password", exact=True).click()
                expect(activation.get_by_role("alert")).to_contain_text("too similar")
                activation.get_by_label("New password", exact=True).fill("Kaveri!River-7742")
                activation.get_by_label("Confirm password", exact=True).fill("Kaveri!River-7742")
                activation.get_by_role("button", name="Set password", exact=True).click()
                expect(activation.get_by_role("status").filter(has_text="Password set successfully")).to_be_visible()
                page.goto(self.frontend + "/in-house-applicators")
                row = page.get_by_role("row").filter(has_text="Pending Browser Employee")
                expect(row.get_by_role("img", name="Registered", exact=True)).to_be_visible()
                expect(row.get_by_role("button", name=re.compile("Resend activation link"))).to_have_count(0)
                self.assertEqual(helpers.db_read(lambda: BharathUser.objects.count()), self.user_count)
                self.assertTrue(helpers.db_read(lambda: ContractorApplicatorTeam.objects.get(pk=self.pending_id).painter.check_password("Kaveri!River-7742")))
                activation.reload()
                expect(activation.get_by_role("alert")).to_contain_text("invalid, expired, or already used")
                result["steps"].append("Separate anonymous employee sets password once; contractor directory refresh shows Registered with no resend; used link rejected and no duplicate identity")

                for section in ["attendance", "wages", "bonus", "leaves"]:
                    page.goto(self.frontend + f"/in-house-applicators?section={section}")
                    page.wait_for_load_state("networkidle")
                    expect(page.get_by_role("searchbox", name="Search employees", exact=True)).to_be_visible()
                    self.assertLessEqual(page.evaluate("document.documentElement.scrollWidth"), 391)
                    self.assertEqual(page.locator("th").filter(has_text=re.compile(r"^Employee ID$")).evaluate("e => getComputedStyle(e).display"), "none")
                self.assertEqual(result["page_errors"], [])
                self.assertEqual(result["blocked_external"], [])
            except BaseException:
                page.screenshot(path=str(OUT / "browser-failure.png"), full_page=True)
                raise
            finally:
                (OUT / "browser-result.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
                if anonymous:
                    anonymous.close()
                context.close()
                browser.close()


if __name__ == "__main__":
    raise SystemExit(helpers.run())
