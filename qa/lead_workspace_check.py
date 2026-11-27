"""Native Playwright lead workflow walkthrough against disposable API 8007."""
import json
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
API, WEB = "http://127.0.0.1:8007", "http://127.0.0.1:5173"
fixture = json.loads((ROOT / "backend/.qa-temp/lead-workspace-fixtures.json").read_text())
output = ROOT / "output/lead-workspace"
output.mkdir(parents=True, exist_ok=True)
with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    try:
        context = browser.new_context(viewport={"width": 1440, "height": 1000}, service_workers="block")
        account = fixture["accounts"][0]
        logged = context.request.post(API + "/api/accounts/login/", data={key: account[key] for key in ("identifier", "password")})
        assert logged.ok, logged.text()
        session = logged.json()
        headers = {"Authorization": "Bearer " + session["access"]}
        context.add_init_script(";".join(f"localStorage.setItem({json.dumps(key)}, {json.dumps(value)})" for key, value in {
            "bharath_access": session["access"], "bharath_refresh": session["refresh"], "bharath_user": json.dumps(session["user"])}.items()))
        def forward(route):
            parsed = urlsplit(route.request.url)
            if parsed.path.startswith("/api/"):
                return route.continue_(url=API + parsed.path + ("?"+parsed.query if parsed.query else ""))
            route.continue_()
        context.route("**/api/**", forward)
        page = context.new_page()
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.on("dialog", lambda dialog: dialog.accept())
        page.goto(WEB + "/opportunities")
        page.wait_for_load_state("networkidle")
        expect(page.get_by_role("heading", name="Leads & follow-ups", exact=True)).to_be_visible()
        visible_leads = page.locator(".lead-list-table-wrap:visible, .lead-list-cards:visible")
        expect(visible_leads.get_by_text(f"QA {fixture['run']} Today", exact=True)).to_be_visible()
        expect(page.get_by_text(re.compile("PRIVATE OTHER CONTRACTOR"))).to_have_count(0)
        page.screenshot(path=str(output / "today-desktop.png"), full_page=True)
        page.set_viewport_size({"width": 390, "height": 844})
        page.screenshot(path=str(output / "today-mobile.png"), full_page=True)
        assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
        page.set_viewport_size({"width": 1440, "height": 1000})
        page.get_by_role("link", name="New lead", exact=True).click()
        page.get_by_role("button", name="Find customer", exact=True).click()
        dialog = page.get_by_role("dialog")
        dialog.get_by_label("Search saved contacts", exact=True).fill(fixture["customer_mobile"])
        with page.expect_response(lambda response: urlsplit(response.url).path == f"/api/quotations/customers/{fixture['customer_pk']}/") as selected:
            dialog.get_by_role("button", name=re.compile("^Use ")).click()
        assert selected.value.ok, selected.value.text()
        expect(dialog).not_to_be_visible()
        page.get_by_role("button", name="Create another enquiry", exact=True).click()
        title = f"QA {fixture['run']} Browser interior painting"
        page.get_by_label("Requested service / enquiry").fill(title)
        page.get_by_label("Requirement details").fill("2BHK walls and ceiling; inspect damp patches.")
        expect(page.get_by_label("Lead source", exact=False)).to_have_count(0)
        expect(page.get_by_label("Source details", exact=True)).to_have_count(0)
        page.get_by_text("Additional details · optional", exact=True).click()
        page.get_by_label("Property", exact=True).select_option(str(fixture["property_pk"]))
        page.screenshot(path=str(output / "capture-desktop.png"), full_page=True)
        with page.expect_response(lambda response: urlsplit(response.url).path == "/api/quotations/leads/" and response.request.method == "POST") as created:
            page.get_by_role("button", name="Save lead", exact=True).click()
        assert created.value.ok, created.value.text()
        lead = created.value.json()
        assert lead["source"] == "EXISTING_CUSTOMER" and not lead["source_detail"]
        page.wait_for_url(f"**/opportunities/{lead['id']}")
        expect(page.get_by_role("heading", name=lead["customer_name"], exact=True)).to_be_visible()
        expect(page.get_by_text(title, exact=True)).to_be_visible()
        expect(page.get_by_role("tab", name="Overview", exact=True)).to_have_attribute("aria-selected", "true")
        expect(page.get_by_role("dialog", name="Record follow-up", exact=True)).to_have_count(0)
        page.get_by_role("button", name="Record follow-up", exact=True).click()
        page.get_by_label("Outcome", exact=False).select_option("CALL_LATER")
        page.get_by_label("Conversation / notes").fill("Customer wants a quotation after the visit.")
        page.get_by_label("Next action", exact=True).fill("Call about quotation approval")
        future = datetime.now(timezone(timedelta(hours=5, minutes=30))) + timedelta(days=1)
        page.get_by_label("Next follow-up · India time", exact=True).fill(future.strftime("%Y-%m-%dT%H:%M"))
        followup_dialog = page.get_by_role("dialog", name="Record follow-up", exact=True)
        followup_dialog.locator("form").get_by_role("button", name="Close", exact=True).click()
        expect(followup_dialog).not_to_be_visible()
        page.get_by_role("tab", name="Activity", exact=True).click()
        page.get_by_role("tab", name="Overview", exact=True).click()
        page.get_by_role("button", name="Record follow-up", exact=True).click()
        expect(page.get_by_label("Outcome", exact=False)).to_have_value("CALL_LATER")
        expect(page.get_by_label("Conversation / notes")).to_have_value("Customer wants a quotation after the visit.")
        page.get_by_role("button", name="Save follow-up", exact=True).click()
        expect(page.get_by_text("Follow-up recorded.", exact=True)).to_be_visible()
        page.get_by_role("tab", name="Activity", exact=True).click()
        expect(page.get_by_text("Customer wants a quotation after the visit.", exact=True)).to_be_visible()
        page.get_by_role("tab", name="Overview", exact=True).click()
        page.screenshot(path=str(output / "detail-desktop.png"), full_page=True)
        page.set_viewport_size({"width": 390, "height": 844})
        page.screenshot(path=str(output / "detail-mobile.png"), full_page=True)
        assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
        page.set_viewport_size({"width": 1440, "height": 1000})
        print("Captured lead, reused customer and recorded shared follow-up", flush=True)
        page.get_by_role("tab", name="Linked records", exact=True).click()
        page.get_by_role("link", name="Schedule visit", exact=True).click()
        visit_form = page.get_by_role("dialog")
        expect(visit_form.get_by_label("Opportunity", exact=False)).to_have_value(str(lead["id"]))
        visit_form.get_by_label("Date", exact=False).fill(future.strftime("%Y-%m-%d"))
        visit_form.get_by_label("Notes", exact=True).fill("Inspect damp patches before quoting")
        visit_form.get_by_role("button", name="Schedule visit", exact=True).click()
        expect(visit_form).not_to_be_visible()
        quote = context.request.post(API + "/api/quotations/", headers=headers, data={
            "customer": fixture["customer_pk"], "property": fixture["property_pk"], "lead": lead["id"], "quotation_type": "MANUAL_LUMPSUM",
            "items": [{"description": "Interior painting", "quantity": "1", "rate": "5000", "calculation_method": "MANUAL"}],
        })
        assert quote.ok, quote.text()
        quote_id = quote.json()["id"]
        page.goto(WEB + f"/opportunities/{lead['id']}")
        page.wait_for_load_state("networkidle")
        page.get_by_role("tab", name="Linked records", exact=True).click()
        expect(page.get_by_text(re.compile("Draft ·"))).to_be_visible()
        page.goto(WEB + f"/quotations/{quote_id}")
        page.wait_for_load_state("networkidle")
        with page.expect_response(lambda response: urlsplit(response.url).path.endswith(f"/{quote_id}/submit/")) as sent:
            page.get_by_role("button", name=re.compile("Submit to Customer")).click()
        assert sent.value.ok, sent.value.text()
        portal = fixture["accounts"][-1]
        portal_login = context.request.post(API + "/api/accounts/login/", data={key: portal[key] for key in ("identifier", "password")})
        portal_headers = {"Authorization": "Bearer " + portal_login.json()["access"]}
        accepted = context.request.post(API + f"/api/quotations/customer-portal/quotations/{quote_id}/action/", headers=portal_headers, data={"action": "APPROVE"})
        assert accepted.ok, accepted.text()
        page.goto(WEB + f"/opportunities/{lead['id']}")
        page.wait_for_load_state("networkidle")
        detail = context.request.get(API + f"/api/quotations/leads/{lead['id']}/", headers=headers).json()
        assert detail["workflow_stage"] == "WON" and not detail["is_closed"], detail
        page.screenshot(path=str(output / "accepted-desktop.png"), full_page=True)
        print("Scheduled visit, shared quotation and received customer acceptance", flush=True)
        pending_id = fixture["leads"]["Payment pending"]
        page.goto(WEB + f"/opportunities/{pending_id}")
        page.wait_for_load_state("networkidle")
        expect(page.get_by_role("link", name="Collect payment", exact=True)).to_be_visible()
        page.screenshot(path=str(output / "completed-payment-pending.png"), full_page=True)
        pending = context.request.get(API + f"/api/quotations/leads/{pending_id}/", headers=headers).json()
        invoices = context.request.get(API + "/api/quotations/invoices/", headers=headers).json()
        invoice = next(row for row in invoices if row.get("quotation") == pending["quotation_id"])
        page.get_by_role("link", name="Collect payment", exact=True).click()
        page.wait_for_url(lambda url: urlsplit(str(url)).path == "/invoices")
        page.wait_for_load_state("networkidle")
        page.get_by_role("button", name=re.compile(r"^Payments(?: \(\d+\))?$")).click()
        payment_form = page.get_by_role("heading", name="Record payment received", exact=True).locator("..")
        payment_form.get_by_label("Amount", exact=True).fill("4000")
        payment_form.get_by_label("Payment mode", exact=False).select_option("CASH")
        page.screenshot(path=str(output / "collect-payment-form.png"), full_page=True)
        with page.expect_response(lambda response: urlsplit(response.url).path.endswith(f"/invoices/{invoice['id']}/payments/")) as settled:
            payment_form.get_by_role("button", name="Add payment", exact=True).click()
        assert settled.value.ok, settled.value.text()
        page.goto(WEB + f"/opportunities/{pending_id}"); page.wait_for_load_state("networkidle")
        expect(page.get_by_text("Closed · Settled", exact=True)).to_be_visible()
        page.screenshot(path=str(output / "settled-history.png"), full_page=True)
        other = fixture["accounts"][1]
        other_login = context.request.post(API + "/api/accounts/login/", data={key: other[key] for key in ("identifier", "password")})
        denied = context.request.get(API + f"/api/quotations/leads/{lead['id']}/", headers={"Authorization": "Bearer " + other_login.json()["access"]})
        assert denied.status == 404
        assert not errors, errors
        result = {"result": "PASS", "lead": lead["id"], "quotation": quote_id, "checks": ["daily queues", "capture", "duplicate enquiry choice", "follow-up", "site visit", "draft versus sent", "customer acceptance", "completed unpaid", "settlement", "contractor isolation", "desktop/mobile"]}
        (output / "results.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
        print(json.dumps(result), flush=True)
        context.close()
    except Exception:
        page.screenshot(path=str(output / "failure.png"), full_page=True)
        print(page.locator("select").evaluate_all("elements => elements.map(element => ({label: element.labels?.[0]?.textContent, value: element.value, disabled: element.disabled}))"), flush=True)
        raise
    finally:
        browser.close()
