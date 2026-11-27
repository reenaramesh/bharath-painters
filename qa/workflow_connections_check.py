"""Real React/Django workflow connections on guarded disposable PostgreSQL.

Run: backend/.qa-venv/Scripts/python.exe qa/workflow_connections_check.py
--test __main__.WorkflowConnectionBrowserTests
"""
from contextlib import contextmanager, suppress
from datetime import timedelta
import importlib.util
import json
import os
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "output/workflow-connections"
OUT.mkdir(parents=True, exist_ok=True)
connection = json.loads((ROOT / "output/application-audit/postgres-connection.json").read_text())
os.environ["DATABASE_URL"] = connection["url"]
os.environ["DJANGO_SETTINGS_MODULE"] = "config.settings"
sys.path.insert(0, str(ROOT / "backend"))
import django
django.setup()

from django.test import LiveServerTestCase
from django.utils import timezone
from playwright.sync_api import sync_playwright, expect
from qa.application_audit_workflows import WorkflowFixtures
from quotations.models import Customer, CustomerFollowUp, Invoice, PropertyMeasurement, SiteVisit
from jobs.models import WorkSchedule
from outsourcing.models import SubcontractWorkOrder, AdditionalWorkRequest
from call_inbox.models import CallInboxEvent
from accounts.mobile import normalize_mobile

expect.set_options(timeout=20000)
spec = importlib.util.spec_from_file_location("browser_helpers", ROOT / "qa/application_audit_browser_workflows.py")
helpers = importlib.util.module_from_spec(spec)
spec.loader.exec_module(helpers)


class WorkflowConnectionBrowserTests(WorkflowFixtures, LiveServerTestCase):
    frontend = "http://127.0.0.1:5187"
    host = "127.0.0.1"
    make_context = helpers.RealBrowserWorkflowTests.make_context
    login = helpers.RealBrowserWorkflowTests.login

    def setUp(self):
        WorkflowFixtures.setUp(self)
        self.create_accepted_project()

    @contextmanager
    def journey(self, name):
        result = {"steps": [], "api": [], "payment_requests": [], "screenshots": [], "page_errors": [], "blocked_external": [], "intentional_failures": [], "status": "running"}
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(headless=True)
            context = self.make_context(browser, result)
            page = context.new_page()
            page.set_default_timeout(20000)
            page.set_default_navigation_timeout(30000)
            page.on("pageerror", lambda error: result["page_errors"].append(str(error)))
            try:
                self.login(page, self.contractor)
                yield page, context, result
                self.assertEqual(result["page_errors"], [])
                self.assertEqual(result["blocked_external"], [])
                self.assertEqual([entry for entry in result["api"] if entry["status"] >= 400], [])
                result["status"] = "passed"
            except BaseException as error:
                result["status"] = "failed"
                result["failure"] = str(error)
                with suppress(Exception):
                    page.screenshot(path=str(OUT / f"{name}-failure.png"), full_page=True, animations="disabled")
                    (OUT / f"{name}-failure-dom.txt").write_text(page.locator("body").inner_text(), encoding="utf-8")
                raise
            finally:
                (OUT / f"{name}-result.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
                context.close()
                browser.close()

    def capture(self, page, result, name):
        for width in [360, 390, 430, 768, 1440]:
            page.set_viewport_size({"width": width, "height": 1000})
            page.evaluate("window.scrollTo(0, 0)")
            self.assertLessEqual(page.evaluate("document.documentElement.scrollWidth"), width + 1, f"{name}: horizontal overflow at {width}")
            if width < 768 and "/site-visits" in page.url:
                for card in page.locator(".crm-visit-card").all():
                    details = card.locator(".crm-visit-details").bounding_box()
                    actions = card.locator(".crm-visit-actions").bounding_box()
                    self.assertGreater(details["width"], width - 100, "Visit details must remain readable on phones")
                    self.assertGreaterEqual(actions["y"] + 1, details["y"] + details["height"], "Phone visit actions must follow details")
            path = OUT / f"{name}-{width}.png"
            page.screenshot(path=str(path), full_page=True, animations="disabled", caret="hide")
            result["screenshots"].append(path.name)
        page.set_viewport_size({"width": 390, "height": 844})

    def go(self, page, path):
        page.goto(self.frontend + path)
        page.wait_for_load_state("networkidle")

    def test_finance_completed_invoice_and_old_overdue_collection(self):
        self.create_confirmed_schedule()
        self.api(self.contractor, "work-schedule-payment", {"action": "RECORD", "amount": "100", "mode": "CASH"}, args=(self.schedule.pk,))
        for action in ["ACCEPT", "START", "COMPLETE"]:
            self.api(self.painter, "painter-assignment-progress", {"action": action}, args=(self.assignment.pk,))
        old = self.api(self.contractor, "invoice-list-create", {"customer": self.customer.pk, "property": self.property.pk, "tax_mode": "NON_GST", "items": [{"service": "Painting", "description": "Old unpaid collection", "unit": "Job", "quantity": 1, "rate": 250}]}, status=201)
        Invoice.objects.filter(pk=old["id"]).update(invoice_date=self.today - timedelta(days=40), due_date=self.today - timedelta(days=20))
        before = Invoice.objects.count()
        with self.journey("finance") as (page, context, result):
            expect(page.get_by_role("heading", name="Completed projects awaiting invoice (1)", exact=True)).to_be_visible()
            expect(page.get_by_role("link", name=re.compile(r"^Outstanding invoices:.*250"))).to_be_visible()
            expect(page.get_by_role("link", name=re.compile(r"^Overdue collections:.*250"))).to_be_visible()
            self.assertEqual(helpers.db_read(lambda: Invoice.objects.count()), before)
            self.capture(page, result, "dashboard-finance")
            page.get_by_role("link", name=re.compile(r"^Overdue collections:")).click()
            expect(page).to_have_url(re.compile(r"/invoices\?collections=overdue$"))
            expect(page.get_by_text(old["invoice_number"], exact=True).first).to_be_visible()
            expect(page.get_by_role("status").filter(has_text="Overdue collections")).to_be_visible()
            self.capture(page, result, "overdue-collections")
            self.go(page, "/dashboard")
            page.get_by_role("link", name=re.compile("Journey Customer Journey Home Prepare final invoice")).click()
            expect(page).to_have_url(re.compile(rf"/quotations/{self.quotation.pk}\?action=invoice$"))
            dialog = page.get_by_role("dialog", name="Confirm HSN/SAC codes", exact=True)
            expect(dialog).to_be_visible()
            self.assertEqual(helpers.db_read(lambda: Invoice.objects.count()), before)
            dialog.get_by_role("textbox").fill("995473")
            self.capture(page, result, "invoice-hsn-dialog")
            with page.expect_response(lambda response: response.request.method == "POST" and response.url.endswith("/quotations/invoices/")) as created:
                dialog.get_by_role("button", name="Create & Preview", exact=True).click()
            self.assertEqual(created.value.status, 201)
            def invoice_state():
                invoice = Invoice.objects.get(quotation=self.quotation)
                return str(invoice.amount_paid), str(invoice.balance_due), invoice.items[0].get("hsn_sac")
            self.assertEqual(helpers.db_read(invoice_state), ("100.00", "900.00", "995473"))
            self.go(page, "/dashboard")
            expect(page.get_by_role("heading", name=re.compile("Completed projects awaiting invoice"))).to_have_count(0)
            result["steps"].append("Dashboard finance reads create no invoice; overdue link includes 40-day-old unpaid invoice; final invoice requires HSN dialog explicit create; advance 100 reconciled once, due 900; queue disappears on return")

    def test_kickoff_new_proposal_and_existing_payment_controls(self):
        with self.journey("kickoff") as (page, context, result):
            page.get_by_role("link", name=re.compile("Journey Customer Journey Home Propose work dates")).click()
            dialog = page.get_by_role("dialog", name="Schedule work dates", exact=True)
            expect(dialog).to_be_visible()
            expect(dialog.get_by_role("combobox", name="Accepted quotation", exact=True)).to_have_value(str(self.quotation.pk))
            self.capture(page, result, "kickoff-proposal")
            dialog.get_by_role("button", name="Propose dates", exact=True).click()
            expect(dialog).to_have_count(0)
            schedule_id = helpers.db_read(lambda: WorkSchedule.objects.get(quotation=self.quotation).pk)
            self.assertEqual(helpers.db_read(lambda: WorkSchedule.objects.filter(quotation=self.quotation).count()), 1)
            self.go(page, "/dashboard")
            page.get_by_role("link", name=re.compile("Journey Customer Journey Home Await date confirmation")).click()
            expect(page.get_by_role("dialog", name="Schedule work dates", exact=True)).to_have_count(0)
            expect(page.get_by_role("button", name="Request advance", exact=True)).to_have_count(0)
            helpers.db_read(lambda: self.api(self.customer_user, "work-schedule-accept", {}, args=(schedule_id,)))
            self.go(page, "/dashboard")
            page.get_by_role("link", name=re.compile("Journey Customer Journey Home Request kickoff advance")).click()
            expect(page.get_by_role("button", name="Request advance", exact=True)).to_be_visible()
            expect(page.get_by_role("button", name="Payment received directly", exact=True)).to_be_visible()
            expect(page.get_by_role("dialog", name="Schedule work dates", exact=True)).to_have_count(0)
            self.capture(page, result, "kickoff-existing-controls")
            self.assertEqual(helpers.db_read(lambda: WorkSchedule.objects.filter(quotation=self.quotation).count()), 1)
            result["steps"].append("Accepted unscheduled queue opens preselected proposal; explicit proposal creates one schedule; pending dates expose no advance request; confirmed existing schedule opens payment controls without duplicate proposal")

    def test_visit_completion_failure_prefill_and_measurement_resume(self):
        visit = SiteVisit.objects.create(contractor=self.contractor, customer=self.customer, property=self.property, opportunity=self.lead, scheduled_date=self.today, notes="Measured handoff")
        draft_data = self.api(self.contractor, "property-measurement-records", {"measured_on": str(self.today), "status": "DRAFT"}, kwargs={"property_id": self.property.pk}, status=201)
        draft = PropertyMeasurement.objects.get(pk=draft_data["id"])
        self.api(self.contractor, "measurement-surface-list-create", {"work_area": "EXTERIOR", "surface_type": "WALL", "name": "Draft measured wall", "length": 4, "breadth": 5}, kwargs={"property_id": self.property.pk}, query=f"?measurement={draft.pk}", status=201)
        with self.journey("visits") as (page, context, result):
            self.go(page, "/site-visits")
            self.assertEqual(helpers.db_read(lambda: SiteVisit.objects.get(pk=visit.pk).status), "SCHEDULED")
            self.capture(page, result, "visit-phone-layout")
            failure = {"once": False}
            def completion_failure(route):
                if route.request.method == "PATCH" and not failure["once"]:
                    failure["once"] = True
                    result["intentional_failures"].append({"path": "site-visit completion", "status": 503})
                    route.fulfill(status=503, json={"detail": "Visit completion temporarily unavailable"})
                else:
                    route.fallback()
            context.route(f"**/quotations/site-visits/{visit.pk}/", completion_failure)
            page.get_by_role("button", name="Complete & create quotation", exact=True).click()
            expect(page.get_by_role("alert")).to_contain_text("Visit completion temporarily unavailable")
            expect(page).to_have_url(self.frontend + "/site-visits")
            self.assertEqual(helpers.db_read(lambda: SiteVisit.objects.get(pk=visit.pk).status), "SCHEDULED")
            page.get_by_role("button", name="Complete & create quotation", exact=True).click()
            expect(page).to_have_url(re.compile(rf"/quotations/new\?customer={self.customer.pk}&property={self.property.pk}&lead={self.lead.pk}$"))
            expect(page.get_by_role("textbox", name="Customer", exact=True)).to_have_value("Journey Customer")
            expect(page.get_by_role("combobox", name="Property", exact=True)).to_have_value(str(self.property.pk))
            self.assertEqual(helpers.db_read(lambda: SiteVisit.objects.get(pk=visit.pk).status), "COMPLETED")
            self.capture(page, result, "quotation-prefill")
            page.get_by_role("textbox", name="Customer", exact=True).fill("No such customer")
            expect(page.get_by_text("No matching customers found.", exact=True)).to_be_visible()
            page.get_by_role("textbox", name="Customer", exact=True).fill("Journey")
            page.get_by_role("button", name="Journey Customer", exact=True).click()
            expect(page.get_by_role("textbox", name="Customer", exact=True)).to_have_value("Journey Customer")
            self.go(page, "/site-visits")
            page.get_by_role("button", name="Completed / Past (1)", exact=True).click()
            page.get_by_role("button", name="Open measurement", exact=True).click()
            expect(page).to_have_url(re.compile(rf"/properties/{self.property.pk}/measurements\?measurement={draft.pk}$"))
            expect(page.get_by_role("heading", name="Measurements", exact=True)).to_be_visible()
            expect(page.get_by_role("button", name="Submit", exact=True)).to_be_visible()
            self.capture(page, result, "measurement-resume")
            self.assertEqual(helpers.db_read(lambda: PropertyMeasurement.objects.filter(pk=draft.pk, status="IN_PROGRESS", submitted_at__isnull=True).count()), 1)
            result["steps"].append("Visit remains scheduled on read and failed completion; retry completes before quotation navigation with visible customer/property and lead URL; customer clear/search works; completed visit resumes existing draft measurement")

    def test_call_conversion_retains_error_no_duplicates_explicit_share_and_visit(self):
        event = CallInboxEvent.objects.create(contractor=self.contractor, phone_number="9011803301", normalized_mobile=normalize_mobile("9011803301"), occurred_at=timezone.now(), call_status="MISSED", idempotency_key="workflow-browser-call")
        date = str(self.today + timedelta(days=3))
        with self.journey("calls") as (page, context, result):
            page.get_by_role("link", name=re.compile("9011803301.*Convert & book site visit")).click()
            dialog = page.get_by_role("dialog", name="Convert & book site visit", exact=True)
            expect(dialog).to_be_visible()
            dialog.get_by_label("Customer name", exact=False).fill("Workflow Caller")
            dialog.get_by_label("Visit date", exact=False).fill(date)
            dialog.get_by_label("Visit time", exact=False).fill("11:30")
            dialog.get_by_role("textbox", name="Visit notes", exact=True).fill("Inspect front room walls")
            self.capture(page, result, "call-conversion-form")
            failure = {"once": False}
            def booking_failure(route):
                if not failure["once"]:
                    failure["once"] = True
                    result["intentional_failures"].append({"path": "call booking", "status": 503})
                    route.fulfill(status=503, json={"detail": "Visit booking temporarily unavailable"})
                else:
                    route.fallback()
            context.route(f"**/call-inbox/events/{event.pk}/book-site-visit/", booking_failure)
            dialog.get_by_role("button", name="Convert & book site visit", exact=True).click()
            expect(dialog.get_by_role("alert")).to_contain_text("Visit booking temporarily unavailable")
            expect(dialog.get_by_label("Customer name", exact=False)).to_have_value("Workflow Caller")
            expect(dialog.get_by_label("Visit date", exact=False)).to_have_value(date)
            expect(dialog.get_by_label("Visit time", exact=False)).to_have_value("11:30")
            expect(dialog.get_by_role("textbox", name="Visit notes", exact=True)).to_have_value("Inspect front room walls")
            self.assertEqual(helpers.db_read(lambda: Customer.objects.filter(name="Workflow Caller").count()), 1)
            self.assertEqual(helpers.db_read(lambda: CustomerFollowUp.objects.filter(comment="Inspect front room walls").count()), 0)
            dialog.get_by_role("button", name="Convert & book site visit", exact=True).click()
            booked = page.get_by_role("dialog", name="Site visit booked", exact=True)
            expect(booked).to_be_visible()
            def booking_state():
                saved = CallInboxEvent.objects.get(pk=event.pk)
                followup = saved.booked_follow_up
                return saved.booked_follow_up_id, followup.follow_up_type, followup.is_completed, CustomerFollowUp.objects.filter(customer_id=saved.matched_customer_id).count(), Customer.objects.filter(name="Workflow Caller").count()
            state = helpers.db_read(booking_state)
            self.assertEqual(state[1:], ("SITE_VISIT", False, 1, 1))
            expect(page.get_by_role("dialog", name="Customer activation ready", exact=True)).to_have_count(0)
            booked.get_by_role("button", name="Share customer activation link", exact=True).click()
            share = page.get_by_role("dialog", name="Customer activation ready", exact=True)
            expect(share).to_be_visible()
            self.assertTrue(share.get_by_role("link", name="Share on WhatsApp", exact=True).get_attribute("href").startswith("https://wa.me/"))
            self.capture(page, result, "call-explicit-activation-share")
            share.get_by_role("button", name="Done", exact=True).click()
            booked.get_by_role("link", name="Open site visit", exact=True).click()
            expect(page).to_have_url(re.compile(rf"/site-visits\?followup={state[0]}&date={date}$"))
            expect(page.get_by_label("Filter site visits by date", exact=True)).to_have_value(date)
            selected = page.locator('[aria-current="true"]').filter(has_text="Workflow Caller")
            expect(selected).to_be_visible()
            expect(selected).to_contain_text("Inspect front room walls")
            expect(selected.get_by_role("button", name="Complete & open measurement", exact=True)).to_have_count(0)
            self.capture(page, result, "call-booked-visit-selected")
            self.go(page, f"/call-inbox?event={event.pk}&action=book")
            expect(page).to_have_url(re.compile(rf"/site-visits\?followup={state[0]}&date={date}$"))
            self.go(page, "/dashboard")
            expect(page.get_by_role("heading", name=re.compile("New enquiries and missed calls"))).to_have_count(0)
            self.assertEqual(helpers.db_read(booking_state), state)
            result["steps"].append("Unknown missed caller dashboard opens conversion; intentional booking failure retains all fields after one customer creation; retry creates exactly one SITE_VISIT; activation share opens only by explicit click, no outbound messaging; selected visit date/upcoming row highlighted, no invented property measurement; revisiting call reopens same visit; call queue clears")

    def test_subcontract_review_and_extra_decision_handoffs(self):
        review = SubcontractWorkOrder.objects.create(reference="WO-BROWSER-REVIEW", quotation=self.quotation, main_contractor=self.contractor, receiving_contractor=self.receiving, status="SUBMITTED_FOR_REVIEW", project_title="Browser submitted review", created_by=self.contractor)
        extra_work = SubcontractWorkOrder.objects.create(reference="WO-BROWSER-EXTRA", quotation=self.quotation, main_contractor=self.contractor, receiving_contractor=self.receiving, status="COMPLETED", project_title="Browser completed extra work", created_by=self.contractor)
        extra = AdditionalWorkRequest.objects.create(work_order=extra_work, requested_by=self.receiving, description="Browser extra wall preparation", estimated_amount="150")
        with self.journey("subcontracts") as (page, context, result):
            expect(page.get_by_role("heading", name="Subcontract work awaiting review (1)", exact=True)).to_be_visible()
            expect(page.get_by_role("heading", name="Additional work awaiting decision (1)", exact=True)).to_be_visible()
            page.get_by_role("link", name=re.compile("Browser submitted review.*Review submitted work")).click()
            expect(page).to_have_url(self.frontend + f"/subcontract-work-orders/{review.pk}")
            expect(page.get_by_role("button", name="Approve as complete", exact=True)).to_be_visible()
            self.go(page, "/dashboard")
            page.get_by_role("link", name=re.compile("Browser completed extra work.*Review additional work")).click()
            expect(page).to_have_url(re.compile(rf"/subcontract-work-orders/{extra_work.pk}"))
            expect(page.get_by_text("Browser extra wall preparation", exact=True)).to_be_visible()
            page.get_by_placeholder("Approved amount", exact=True).fill("125")
            self.capture(page, result, "subcontract-extra-decision")
            page.get_by_role("button", name="Approve", exact=True).click()
            expect(page.get_by_text(re.compile(r"Approved at.*125"))).to_be_visible()
            self.assertEqual(helpers.db_read(lambda: (AdditionalWorkRequest.objects.get(pk=extra.pk).status, str(AdditionalWorkRequest.objects.get(pk=extra.pk).approved_amount))), ("APPROVED", "125.00"))
            self.go(page, "/dashboard")
            expect(page.get_by_role("heading", name=re.compile("Additional work awaiting decision"))).to_have_count(0)
            expect(page.get_by_role("heading", name="Subcontract work awaiting review (1)", exact=True)).to_be_visible()
            result["steps"].append("Owned submitted review links to existing approval control; pending extra work remains visible on completed parent and opens existing amount decision; real UI approves 125 and dashboard refresh removes only decided extra queue")


if __name__ == "__main__":
    raise SystemExit(helpers.run())
