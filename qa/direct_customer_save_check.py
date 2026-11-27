"""Native Playwright walkthrough against the isolated customer-save backend."""
import json
import re
from pathlib import Path
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
API = "http://127.0.0.1:8007"
FRONTEND = "http://127.0.0.1:5173"
fixture = json.loads((ROOT / "backend/.qa-temp/direct-customer-browser-fixtures.json").read_text())
output = ROOT / "output/direct-customer-save"
output.mkdir(parents=True, exist_ok=True)
results = []

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    try:
        for account in fixture["accounts"][:2]:
            context = browser.new_context(viewport={"width": 1440, "height": 1000}, service_workers="block")
            login = context.request.post(API + "/api/accounts/login/", data={
                key: account[key] for key in ("identifier", "password")
            })
            assert login.ok, (login.status, login.text()[:200])
            session = login.json()
            headers = {"Authorization": "Bearer " + session["access"]}
            errors, requests = [], []
            context.add_init_script(";".join(
                f"localStorage.setItem({json.dumps(key)}, {json.dumps(value)})"
                for key, value in {
                    "bharath_access": session["access"], "bharath_refresh": session["refresh"],
                    "bharath_user": json.dumps(session["user"]),
                }.items()
            ))

            def forward(route):
                parsed = urlsplit(route.request.url)
                if not parsed.path.startswith("/api/"):
                    return route.continue_()
                return route.continue_(url=API + parsed.path + ("?" + parsed.query if parsed.query else ""))

            context.route("**/api/**", forward)
            page = context.new_page()
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.on("request", lambda request: requests.append(request.url))
            page.goto(FRONTEND + "/customers")
            page.wait_for_load_state("networkidle")
            print("Loaded customer directory for contractor " + account["label"], flush=True)
            page.get_by_role("button", name="Add customer", exact=True).click()
            dialog = page.get_by_role("dialog")
            expect(dialog.get_by_label("Customer name")).to_have_count(0)
            dialog.get_by_label("Mobile number").fill(fixture["customer_mobile"])
            dialog.get_by_role("button", name="Search", exact=True).click()
            expect(dialog.get_by_text("New client!", exact=True)).to_be_visible()
            expect(dialog.get_by_text("Add their name to save.", exact=True)).to_have_count(0)
            expect(dialog.get_by_text("Customer not found in your contacts", exact=True)).to_have_count(0)
            own_name = "QA Direct Contact " + account["label"]
            dialog.get_by_label("Customer name").fill(own_name)
            with page.expect_response(lambda response: urlsplit(response.url).path == "/api/quotations/customers/"
                                      and response.request.method == "POST") as saved_response:
                dialog.get_by_role("button", name="Save customer", exact=True).click()
            saved = saved_response.value.json()
            assert saved_response.value.ok, saved
            assert saved["connection_status"] == "CONNECTED", saved
            assert saved["name"] == own_name and saved["email"] == "", saved
            expect(dialog).not_to_be_visible()
            assert not any("check-mobile" in url for url in requests)
            page.get_by_label("Search by customer ID, name, mobile, city or email").fill(own_name)
            expect(page.get_by_text(own_name, exact=True).first).to_be_visible()
            expect(page.get_by_text("Existing customer found", exact=False)).to_have_count(0)
            page.screenshot(path=str(output / f"contractor-{account['label']}-customer.png"), full_page=True)
            page.set_viewport_size({"width": 390, "height": 844})
            page.get_by_role("button", name="Add customer", exact=True).click()
            mobile_dialog = page.get_by_role("dialog")
            mobile_input = mobile_dialog.get_by_label("Mobile number")
            for _ in range(4):
                if mobile_input.evaluate("element => element === document.activeElement"):
                    break
                page.keyboard.press("Tab")
            expect(mobile_input).to_be_focused()
            page.screenshot(path=str(output / f"contractor-{account['label']}-mobile-add.png"), full_page=True)
            assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
            mobile_dialog.get_by_role("button", name=re.compile("Close|Cancel")).first.click()
            page.set_viewport_size({"width": 1440, "height": 1000})
            print("Saved private contact without approval for " + account["label"], flush=True)
            property_response = context.request.post(API + "/api/quotations/properties/", headers=headers, data={
                "customer": saved["id"], "name": "QA Direct Site " + account["label"],
            })
            assert property_response.ok, property_response.text()
            property_obj = property_response.json()
            quote_response = context.request.post(API + "/api/quotations/", headers=headers, data={
                "customer": saved["id"], "property": property_obj["id"], "quotation_type": "MANUAL_LUMPSUM",
                "items": [{"description": "QA painting work", "quantity": "1", "rate": "5000", "calculation_method": "MANUAL"}],
            })
            assert quote_response.ok, quote_response.text()
            quote = quote_response.json()
            page.goto(FRONTEND + f"/quotations/{quote['id']}")
            page.wait_for_load_state("networkidle")
            send = page.get_by_role("button", name=re.compile("Submit to Customer"))
            expect(send).to_be_enabled()
            page.once("dialog", lambda dialog: dialog.accept())
            with page.expect_response(lambda response: urlsplit(response.url).path.endswith(f"/quotations/{quote['id']}/submit/")) as sent:
                send.click()
            assert sent.value.ok, sent.value.text()
            assert sent.value.json()["status"] == "SENT"
            page.wait_for_load_state("networkidle")
            page.screenshot(path=str(output / f"contractor-{account['label']}-share.png"), full_page=True)
            assert not errors, errors
            results.append({"contractor": account["label"], "customer_pk": saved["id"],
                            "customer_id": saved["bharath_id"], "quotation": quote["id"], "status": "SENT"})
            context.close()
        assert len({row["customer_id"] for row in results}) == 1
        assert len({row["customer_pk"] for row in results}) == 1
        portal = fixture["accounts"][-1]
        api_context = p.request.new_context(base_url=API)
        login = api_context.post("/api/accounts/login/", data={key: portal[key] for key in ("identifier", "password")})
        assert login.ok, login.text()
        headers = {"Authorization": "Bearer " + login.json()["access"]}
        listing = api_context.get("/api/quotations/customer-portal/quotations/", headers=headers)
        assert listing.ok, listing.text()
        assert {row["quotation"] for row in results} <= {row["id"] for row in listing.json()}
        portal_context = browser.new_context(viewport={"width": 1440, "height": 1000}, service_workers="block")
        portal_session = login.json()
        portal_context.add_init_script(";".join(
            f"localStorage.setItem({json.dumps(key)}, {json.dumps(value)})"
            for key, value in {"bharath_access": portal_session["access"], "bharath_refresh": portal_session["refresh"],
                               "bharath_user": json.dumps(portal_session["user"])}.items()
        ))
        portal_context.route("**/api/**", forward)
        portal_page = portal_context.new_page()
        portal_page.goto(FRONTEND + "/customer-quotations")
        portal_page.wait_for_load_state("networkidle")
        for name in ("QA Contractor A", "QA Contractor B"):
            expect(portal_page.get_by_role("table").get_by_text(name, exact=True).first).to_be_visible()
        portal_page.screenshot(path=str(output / "customer-both-contractors.png"), full_page=True)
        portal_context.close()
        api_context.dispose()
        (output / "results.json").write_text(json.dumps(results, indent=2), encoding="utf-8")
        print(json.dumps({"result": "PASS", "contractors": len(results), "shared_customer_ids": 1,
                          "quotations_sent_without_acceptance": len(results)}), flush=True)
    finally:
        browser.close()
