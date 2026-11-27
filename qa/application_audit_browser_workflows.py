"""Actual Vite React UI + isolated Django LiveServer; no mocked API responses.

Run with backend/.qa-venv/Scripts/python.exe qa/application_audit_browser_workflows.py.
All /api requests are proxied in-process to the disposable PostgreSQL test server.
Only an intentional lost payment response is synthesized, after its real commit.
"""
import argparse
from contextlib import suppress
from concurrent.futures import ThreadPoolExecutor
import importlib.util
import json
import os
from pathlib import Path
import re
import socket
import subprocess
import sys
import time
from urllib.parse import urlsplit
from urllib.error import HTTPError
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "output/application-audit"
sys.path.insert(0, str(ROOT / "backend"))

if __name__ == "__main__":
    connection = json.loads((OUT / "postgres-connection.json").read_text())
    os.environ["DATABASE_URL"] = connection["url"]
    os.environ["DJANGO_SETTINGS_MODULE"] = "config.settings"
    import django
    django.setup()

from django.db import connections
from django.test import LiveServerTestCase
from django.utils import timezone
from playwright.sync_api import sync_playwright, expect
from qa.application_audit_workflows import WorkflowFixtures
from decimal import Decimal
from quotations.models import Customer, Invoice, InvoicePayment, ProjectScope, ContractorConnection
from jobs.models import ApplicatorAttendance, ApplicatorLedgerEntry, WorkSchedulePainter, WorkSchedule, ContractorApplicatorTeam
from outsourcing.models import SubcontractWorkOrder, WorkOrderAssignment, WageRecord


def db_read(callback):
    def run():
        try:
            return callback()
        finally:
            connections.close_all()
    with ThreadPoolExecutor(max_workers=1) as executor:
        return executor.submit(run).result()


class RealBrowserWorkflowTests(WorkflowFixtures, LiveServerTestCase):
    frontend = "http://127.0.0.1:5187"
    host = "127.0.0.1"

    def setUp(self):
        WorkflowFixtures.setUp(self)
        self.create_accepted_project()
        # A real invoice line is essential: payment synchronization recalculates
        # totals from line data rather than trusting fixture totals.
        self.invoice_data = self.api(self.contractor, "invoice-list-create", {
            "customer": self.customer.pk, "property": self.property.pk, "tax_mode": "NON_GST",
            "items": [{"service": "Painting", "description": "Browser payment test", "unit": "Job", "quantity": 1, "rate": 100}],
        }, status=201)

    def make_context(self, browser, result, *, lose_payment=False):
        context = browser.new_context(viewport={"width": 390, "height": 844}, reduced_motion="reduce", service_workers="block")
        state = {"lose_payment": lose_payment}

        def proxy(route):
            request = route.request
            parsed = urlsplit(request.url)
            if not parsed.path.startswith("/api/"):
                if parsed.hostname in {"fonts.googleapis.com", "fonts.gstatic.com"}:
                    # External font availability is outside this isolated API
                    # test. Use the app's system-font fallback deterministically.
                    return route.fulfill(status=200, body="", content_type="text/css")
                if parsed.hostname in {"127.0.0.1", "localhost"} and parsed.port == urlsplit(self.frontend).port:
                    return route.continue_()
                result["blocked_external"].append(request.url)
                return route.abort()
            target = self.live_server_url.replace("localhost", "127.0.0.1") + parsed.path
            if parsed.query:
                target += "?" + parsed.query
            headers = {k: v for k, v in request.headers.items() if k.lower() not in {"host", "content-length"}}
            # A blocking local HTTP request avoids recursively pumping other
            # Playwright route callbacks while this response is still pending.
            try:
                response = urlopen(Request(target, method=request.method, headers=headers,
                                           data=request.post_data_buffer), timeout=15)
            except HTTPError as failure:
                response = failure
            with response:
                response_status = response.status
                response_body = response.read()
                response_headers = {k: v for k, v in response.headers.items()
                                    if k.lower() not in {"content-length", "transfer-encoding", "connection"}}
            result["api"].append({"method": request.method, "path": parsed.path, "status": response_status})
            if request.method == "POST" and re.search(r"/invoices/\d+/payments/$", parsed.path):
                result["payment_requests"].append(json.loads(request.post_data or "{}"))
                if state["lose_payment"]:
                    state["lose_payment"] = False
                    self.assertEqual(response_status, 201)
                    # Backend response deliberately lost after the commit. Retry
                    # must retain request key and avoid an additional payment.
                    return route.fulfill(status=503, json={"detail": "Audit: response lost after payment committed"})
            route.fulfill(status=response_status, body=response_body, headers=response_headers)

        context.route("**/*", proxy)
        return context

    def login(self, page, user):
        page.goto(self.frontend + "/login")
        page.wait_for_load_state("networkidle")
        page.locator('input[type="text"]').first.fill(user.mobile)
        page.locator('input[type="password"]').fill("test-pass")
        page.get_by_role("button", name="Sign in", exact=True).click()
        page.wait_for_url("**/dashboard")
        page.wait_for_load_state("networkidle")

    def capture_widths(self, page, result, name):
        for width in [360, 390, 430, 768, 1440]:
            page.set_viewport_size({"width": width, "height": 1000})
            page.evaluate("window.scrollTo(0, 0)")
            self.assertLessEqual(page.evaluate("document.documentElement.scrollWidth"), width + 1, f"{name} overflow at {width}")
            path = OUT / f"browser-{name}-{width}.png"
            page.screenshot(path=str(path), full_page=True, animations="disabled", caret="hide")
            result["screenshots"].append(path.name)
        page.set_viewport_size({"width": 390, "height": 844})

    def test_real_customer_creation_and_invoice_response_loss_retry(self):
        result = {"steps": [], "api": [], "payment_requests": [], "screenshots": [], "page_errors": [], "blocked_external": [], "native_device": "NOT VERIFIED: no connected native device"}
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(headless=True)
            context = self.make_context(browser, result, lose_payment=True)
            context.tracing.start(screenshots=True, snapshots=True)
            page = context.new_page()
            page.on("pageerror", lambda error: result["page_errors"].append(str(error)))
            try:
                self.login(page, self.contractor)
                page.goto(self.frontend + "/customers")
                page.wait_for_load_state("networkidle")
                page.get_by_role("button", name="Add customer", exact=True).click()
                page.get_by_label("Mobile number", exact=True).fill("9011700099")
                page.get_by_label("Customer name", exact=True).fill("Browser Durable Customer")
                self.capture_widths(page, result, "customer-form")
                page.get_by_role("button", name="Save customer", exact=True).click()
                expect(page.get_by_label("Customer name", exact=True)).to_have_count(0)
                self.assertEqual(db_read(lambda: Customer.objects.filter(normalized_mobile__endswith="9011700099", name="Browser Durable Customer", contractor_id=self.contractor.pk).count()), 1)
                page.get_by_role("button", name="Done", exact=True).click()
                result["steps"].append("Contractor login and customer creation through real React form; durable Customer verified in disposable PostgreSQL")
                page.goto(self.frontend + f"/invoices?invoice={self.invoice_data['id']}")
                expect(page.get_by_role("button", name=re.compile(r"Payments"))).to_be_visible(timeout=20000)
                page.get_by_role("button", name=re.compile(r"Payments")).click()
                page.get_by_label("Amount", exact=True).fill("10")
                page.get_by_label("Payment mode").select_option("CASH")
                self.capture_widths(page, result, "invoice-payment-form")
                page.get_by_role("button", name="Add payment", exact=True).click()
                # The page alert and open invoice panel both retain the error.
                expect(page.get_by_text("Audit: response lost after payment committed", exact=False).last).to_be_visible()
                self.assertEqual(db_read(lambda: InvoicePayment.objects.filter(invoice_id=self.invoice_data["id"]).count()), 1)
                expect(page.get_by_label("Amount", exact=True)).to_have_value("10")
                page.get_by_role("button", name="Add payment", exact=True).click()
                expect(page.get_by_label("Amount", exact=True)).to_have_value("")
                self.assertEqual(len(result["payment_requests"]), 2)
                first, second = result["payment_requests"]
                self.assertTrue(first.get("idempotency_key"), first)
                self.assertEqual(first["idempotency_key"], second["idempotency_key"])
                def payment_state():
                    invoice = Invoice.objects.get(pk=self.invoice_data["id"])
                    return invoice.payments.count(), str(invoice.amount_paid), str(invoice.balance_due)
                self.assertEqual(db_read(payment_state), (1, "10.00", "90.00"))
                result["steps"].append("Invoice payment response lost after real backend commit, form preserves amount; UI retry sends same request key and PostgreSQL contains exactly one payment, paid 10 / due 90")
                self.capture_widths(page, result, "invoice-payment-recovered")
                self.assertEqual(result["page_errors"], [])
            finally:
                (OUT / "browser-customer-invoice-result.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
                with suppress(Exception):
                    page.screenshot(path=str(OUT / "browser-final-state.png"), full_page=True, animations="disabled")
                with suppress(Exception):
                    context.tracing.stop(path=str(OUT / "browser-customer-invoice-trace.zip"))
                try:
                    context.close()
                finally:
                    browser.close()

    def test_painter_assignment_attendance_approval_wage_and_completion(self):
        # Project acceptance, schedule creation, assignment and advance are API
        # setup. Every step below the login is driven through the shipped UI.
        self.create_confirmed_schedule()
        self.api(self.contractor, "work-schedule-payment", {"action": "RECORD", "amount": "100", "mode": "CASH"}, args=(self.schedule.pk,))
        result = {"steps": [], "api": [], "payment_requests": [], "screenshots": [], "page_errors": [], "blocked_external": []}
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(headless=True)
            contexts = []
            def role(user):
                context = self.make_context(browser, result)
                contexts.append(context)
                page = context.new_page()
                page.on("pageerror", lambda error: result["page_errors"].append(str(error)))
                page.on("dialog", lambda dialog: dialog.accept())
                self.login(page, user)
                return page
            try:
                painter = role(self.painter)
                painter.goto(self.frontend + "/painter-assignments")
                painter.wait_for_load_state("networkidle")
                painter.get_by_role("button", name="Accept", exact=True).click()
                expect(painter.get_by_role("button", name="Start", exact=True)).to_be_visible()
                painter.get_by_role("button", name="Start", exact=True).click()
                expect(painter.get_by_role("button", name="Complete", exact=True)).to_be_visible()
                self.assertEqual(db_read(lambda: WorkSchedulePainter.objects.get(pk=self.assignment.pk).status), "IN_PROGRESS")
                self.capture_widths(painter, result, "painter-assignment")
                painter.goto(self.frontend + "/in-house-applicators")
                painter.wait_for_load_state("networkidle")
                painter.get_by_label("Assigned site", exact=True).select_option(str(self.schedule.pk))
                with painter.expect_response(lambda response: response.request.method == "POST" and "/attendance/" in response.url) as submission:
                    painter.get_by_role("button", name="Mark Present", exact=True).click()
                self.assertEqual(submission.value.status, 201)
                self.assertEqual(db_read(lambda: ApplicatorAttendance.objects.get(membership_id=self.member.pk, date=self.today).approval_status), "PENDING")
                self.assertEqual(db_read(lambda: ApplicatorLedgerEntry.objects.filter(membership_id=self.member.pk).count()), 0)
                result["steps"].append("Painter real UI: accepts assignment, starts, selects assigned site, submits pending attendance; no payable earning before approval")
                contractor = role(self.contractor)
                contractor.goto(self.frontend + f"/in-house-applicators/{self.member.pk}?section=attendance")
                contractor.wait_for_load_state("networkidle")
                contractor.get_by_role("button", name="Approve earning", exact=True).click()
                expect(contractor.get_by_role("button", name="Approve earning", exact=True)).to_have_count(0)
                self.assertEqual(db_read(lambda: str(ApplicatorLedgerEntry.objects.get(membership_id=self.member.pk, entry_type="EARNING").amount)), "500.00")
                # Attendance and wages now have separate views. Open the wage
                # view before asserting the unchanged payment form and ledger.
                contractor.goto(self.frontend + f"/in-house-applicators/{self.member.pk}?section=wages")
                contractor.wait_for_load_state("networkidle")
                wages = contractor.locator("#employee-wages")
                wages.get_by_text("Record wage transaction", exact=True).click()
                wages.get_by_label("Amount", exact=True).fill("200")
                wages.get_by_label("Payment mode").select_option("CASH")
                wages.get_by_role("button", name="Save wage transaction", exact=True).click()
                expect(wages.get_by_text("Wage transaction saved.", exact=True)).to_be_visible()
                self.assertEqual(db_read(lambda: str(ApplicatorLedgerEntry.objects.get(membership_id=self.member.pk, entry_type="PAYMENT").amount)), "200.00")
                self.capture_widths(contractor, result, "employee-approved-wages")
                result["steps"].append("Contractor real UI: approves earning once, records wage payment 200; linked earning 500 and separate wage payment persist")
                contractor.goto(self.frontend + "/work-schedules")
                contractor.wait_for_load_state("networkidle")
                painter.goto(self.frontend + "/painter-assignments")
                # Both signed-in pages poll notifications. Wait for the action
                # this step needs rather than requiring all traffic to stop.
                expect(painter.get_by_role("button", name="Complete", exact=True)).to_be_visible(timeout=30000)
                painter.get_by_role("button", name="Complete", exact=True).click()
                expect(painter.get_by_role("button", name="Complete", exact=True)).to_have_count(0)
                contractor.reload()
                contractor.wait_for_load_state("networkidle")
                expect(contractor.get_by_role("button", name="Complete work", exact=True)).to_have_count(0)
                self.assertEqual(db_read(lambda: WorkSchedule.objects.get(pk=self.schedule.pk).status), "COMPLETED")
                result["steps"].append("Painter UI completion automatically completes the parent project; contractor reload reflects completion and PostgreSQL schedule is COMPLETED")
                self.assertEqual(result["page_errors"], [])
            finally:
                (OUT / "browser-workforce-result.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
                for context in contexts:
                    context.close()
                browser.close()

    def test_subcontract_three_role_scope_handoff(self):
        ContractorConnection.objects.create(requester=self.contractor, recipient=self.receiving, status="CONNECTED", accepted_at=timezone.now())
        ContractorApplicatorTeam.objects.create(contractor=self.receiving, painter=self.painter, employment_type="IN_HOUSE")
        scope = ProjectScope.objects.create(quotation=self.quotation, source_quotation_item=self.quotation.items.get(), title="Browser delegated walls", category=self.category, unit=self.unit, quantity=Decimal("100"), unit_rate=Decimal("10"))
        created = self.api(self.contractor, "work-order-list-create", {"quotation": self.quotation.pk, "receiving_contractor": self.receiving.pk, "project_title": "Browser delegated painting", "project_scope_ids": [scope.pk]}, status=201)
        work_id = created["id"]
        result = {"steps": [], "api": [], "payment_requests": [], "screenshots": [], "page_errors": [], "blocked_external": [], "setup": "Accepted measured quotation and draft work order created via real API; transitions and assignment below driven UI"}
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(headless=True)
            contexts = []
            def role(user):
                context = self.make_context(browser, result)
                contexts.append(context)
                page = context.new_page()
                page.on("pageerror", lambda error: result["page_errors"].append(str(error)))
                self.login(page, user)
                page.goto(self.frontend + ("/painter-assignments" if user.role == "PAINTER" else f"/subcontract-work-orders/{work_id}"))
                page.wait_for_load_state("networkidle")
                return page
            def transition(page, label):
                page.get_by_role("button", name=label, exact=True).click()
                with page.expect_response(lambda response: response.request.method == "POST" and response.url.endswith("/transition/")) as response:
                    page.get_by_role("button", name="Yes, " + label.lower(), exact=True).click()
                self.assertEqual(response.value.status, 200)
                page.wait_for_load_state("networkidle")
            try:
                main = role(self.contractor)
                transition(main, "Send to contractor")
                receiving = role(self.receiving)
                transition(receiving, "Accept this work")
                team = receiving.locator("section").filter(has=receiving.get_by_role("heading", name="Your team", exact=True))
                # This existing select has no accessible label. Scope it to the
                # real team panel and its displayed default option.
                team.locator("select").first.select_option(str(self.painter.pk))
                with receiving.expect_response(lambda response: response.request.method == "POST" and response.url.endswith("/assignments/")) as assignment:
                    team.get_by_role("button", name="Assign", exact=True).click()
                self.assertEqual(assignment.value.status, 201)
                receiving.wait_for_load_state("networkidle")
                painter = role(self.painter)
                painter.goto(self.frontend + "/painter-assignments")
                painter.wait_for_load_state("networkidle")
                painter.get_by_role("button", name="Accept", exact=True).click()
                expect(painter.get_by_role("button", name="Start", exact=True)).to_be_visible()
                painter.get_by_role("button", name="Start", exact=True).click()
                expect(painter.get_by_role("button", name="Complete", exact=True)).to_be_visible()
                painter.get_by_role("button", name="Complete", exact=True).click()
                expect(painter.get_by_role("button", name="Complete", exact=True)).to_have_count(0)
                self.assertEqual(db_read(lambda: WorkOrderAssignment.objects.get(work_order_id=work_id).status), "COMPLETED")
                result["steps"].append("Main UI sends work; receiving contractor accepts and assigns employee; painter UI accepts, starts, completes subcontract assignment")
                receiving.reload()
                receiving.wait_for_load_state("networkidle")
                receiving.get_by_role("button", name="Submit for review", exact=True).click()
                receiving.get_by_placeholder("Two coat putty done on internal walls. Ladder work tomorrow.").fill("Browser completed first half")
                receiving.get_by_label("Completed quantity for Browser delegated walls", exact=True).fill("50")
                self.capture_widths(receiving, result, "subcontract-completion-form")
                with receiving.expect_response(lambda response: response.request.method == "POST" and response.url.endswith("/transition/")) as submitted:
                    receiving.get_by_role("button", name="Submit for review", exact=True).click()
                self.assertEqual(submitted.value.status, 200)
                self.assertEqual(db_read(lambda: str(ProjectScope.objects.get(pk=scope.pk).completed_quantity)), "0.00")
                main.reload()
                main.wait_for_load_state("networkidle")
                transition(main, "Approve as complete")
                self.assertEqual(db_read(lambda: str(ProjectScope.objects.get(pk=scope.pk).completed_quantity)), "50.00")
                self.assertEqual(db_read(lambda: ProjectScope.objects.get(pk=scope.pk).status), "IN_PROGRESS")
                self.assertEqual(db_read(lambda: SubcontractWorkOrder.objects.get(pk=work_id).status), "COMPLETED")
                self.capture_widths(main, result, "subcontract-approved-parent")
                result["steps"].append("Receiving UI submits quantity 50/100; parent remains unchanged before main approval, then becomes IN_PROGRESS with exactly 50 completed after main UI approval")
                self.assertEqual(result["page_errors"], [])
            finally:
                (OUT / "browser-subcontract-result.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
                for context in contexts:
                    context.close()
                browser.close()


def run():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--test", default="__main__.RealBrowserWorkflowTests")
    args = parser.parse_args()
    # Own Vite process avoids changing or using the user's existing dev server.
    with socket.socket() as probe:
        if probe.connect_ex(("127.0.0.1", 5187)) == 0:
            raise RuntimeError("Audit port 5187 is already in use; refusing to attach to an unknown server")
    flags = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
    with (OUT / "browser-vite.log").open("w", encoding="utf-8") as log:
        vite_command = ["node", str(ROOT / "frontend/node_modules/vite/bin/vite.js")]
        if os.environ.get("BHARATH_QA_PREVIEW") == "1":
            vite_command.append("preview")
        vite_command.extend(["--host", "127.0.0.1", "--port", "5187", "--strictPort"])
        vite = subprocess.Popen(vite_command, cwd=ROOT / "frontend", stdout=log, stderr=subprocess.STDOUT, creationflags=flags)
        try:
            deadline = time.monotonic() + 60
            while time.monotonic() < deadline:
                with socket.socket() as probe:
                    if probe.connect_ex(("127.0.0.1", 5187)) == 0:
                        break
                if vite.poll() is not None:
                    raise RuntimeError("Audit Vite failed; inspect browser-vite.log")
                time.sleep(.1)
            else:
                raise RuntimeError("Audit Vite did not start")
            spec = importlib.util.spec_from_file_location("audit_runner", ROOT / "qa/application_audit_run.py")
            runner = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(runner)
            return runner.backend_tests(argparse.Namespace(name="browser_workflows", normal_hashing=False, labels=[args.test], verbosity=2, keepdb=True))
        finally:
            vite.terminate()
            vite.wait(timeout=15)


if __name__ == "__main__":
    raise SystemExit(run())
