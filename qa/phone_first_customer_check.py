"""Phone-first browser checks; API writes use the isolated QA server only."""
import json
from pathlib import Path
from secrets import randbelow
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
API = "http://127.0.0.1:8007"
FRONTEND = "http://127.0.0.1:5173"
LOOKUP = "**/api/quotations/customers/lookup-contact/"
fixture = json.loads((ROOT / "backend/.qa-temp/direct-customer-browser-fixtures.json").read_text())
output = ROOT / "output/phone-first-customer"
output.mkdir(parents=True, exist_ok=True)


with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    try:
        context = browser.new_context(viewport={"width": 1440, "height": 1000}, service_workers="block")
        account = fixture["accounts"][0]
        login = context.request.post(API + "/api/accounts/login/", data={key: account[key] for key in ("identifier", "password")})
        assert login.ok, login.text()
        session = login.json()
        headers = {"Authorization": "Bearer " + session["access"]}
        context.add_init_script(";".join(
            f"localStorage.setItem({json.dumps(key)}, {json.dumps(value)})"
            for key, value in {"bharath_access": session["access"], "bharath_refresh": session["refresh"],
                               "bharath_user": json.dumps(session["user"])}.items()
        ))

        def forward(route):
            parsed = urlsplit(route.request.url)
            if not parsed.path.startswith("/api/"):
                return route.continue_()
            return route.continue_(url=API + parsed.path + ("?" + parsed.query if parsed.query else ""))

        context.route("**/api/**", forward)
        page = context.new_page()
        errors, writes = [], []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.on("dialog", lambda dialog: dialog.accept())
        page.on("request", lambda request: writes.append(request.url) if request.method == "POST" and urlsplit(request.url).path == "/api/quotations/customers/" else None)

        def open_form():
            page.get_by_role("button", name="Add customer", exact=True).click()
            dialog = page.get_by_role("dialog")
            expect(dialog.get_by_label("Customer name")).to_have_count(0)
            return dialog

        def check_celebration(dialog, label):
            card = dialog.get_by_role("status")
            expect(card.get_by_text("New client!", exact=True)).to_be_visible()
            expect(card.get_by_text("Add their name to save.", exact=True)).to_have_count(0)
            expect(dialog.get_by_text("Customer not found in your contacts", exact=True)).to_have_count(0)
            expect(card.locator("span[aria-hidden='true'] svg")).to_have_count(3)
            expect(card).to_have_attribute("aria-atomic", "true")
            expect(dialog.get_by_label("Customer name")).to_be_focused()
            assert card.evaluate("element => element.getAnimations({subtree: true}).length") == 0
            for width, height, device in ((1440, 1000, "desktop"), (390, 844, "mobile")):
                page.set_viewport_size({"width": width, "height": height})
                expect(card).to_be_in_viewport()
                assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
                page.screenshot(path=str(output / f"{label}-new-client-{device}.png"), full_page=True)
            page.set_viewport_size({"width": 1440, "height": 1000})
            print(label + " celebration checked on desktop and mobile", flush=True)

        page.goto(FRONTEND + "/customers")
        page.wait_for_load_state("networkidle")
        dialog = open_form()
        dialog.get_by_label("Mobile number").fill(fixture["customer_mobile"].removeprefix("+91"))
        dialog.get_by_role("button", name="Search", exact=True).click()
        expect(dialog.get_by_text("Customer already exists in your contacts", exact=True)).to_be_visible()
        expect(dialog.get_by_text("New client!", exact=True)).to_have_count(0)
        expect(dialog.get_by_text("QA Direct Contact A", exact=True)).to_be_visible()
        expect(dialog.get_by_label("Customer name")).to_have_count(0)
        page.screenshot(path=str(output / "existing-desktop.png"), full_page=True)
        dialog.get_by_role("button", name="Open customer", exact=True).click()
        page.wait_for_url(f"**/customers/{fixture['customer_pk']}")
        assert not writes, writes
        print("Existing contact opens without saving", flush=True)

        page.goto(FRONTEND + "/customers")
        page.wait_for_load_state("networkidle")
        dialog = open_form()
        mobile = dialog.get_by_label("Mobile number")
        mobile.fill("bad number")
        dialog.get_by_role("button", name="Search", exact=True).click()
        expect(dialog.get_by_role("alert")).to_be_visible()
        mobile.fill(fixture["customer_mobile"])
        page.route(LOOKUP, lambda route: route.fulfill(status=503, json={"detail": "Search unavailable. Please try again."}))
        dialog.get_by_role("button", name="Search", exact=True).click()
        expect(dialog.get_by_role("alert")).to_contain_text("Search unavailable")
        page.unroute(LOOKUP)
        dialog.get_by_role("button", name="Search", exact=True).click()
        expect(dialog.get_by_role("button", name="Open customer", exact=True)).to_be_visible()
        mobile.fill("9" + str(randbelow(10**9)).zfill(9))
        expect(dialog.get_by_role("button", name="Search", exact=True)).to_be_enabled()
        expect(dialog.get_by_text("Customer already exists in your contacts", exact=True)).to_have_count(0)

        held = []
        page.route(LOOKUP, lambda route: held.append(route))
        mobile.fill(fixture["customer_mobile"])
        with page.expect_request(LOOKUP):
            dialog.get_by_role("button", name="Search", exact=True).click()
        new_number = "9" + str(randbelow(10**9)).zfill(9)
        mobile.fill(new_number)
        assert len(held) == 1
        held[0].fulfill(json={"state": "FOUND", "can_use": True, "normalized_mobile": fixture["customer_mobile"],
                              "customer": {"id": fixture["customer_pk"], "name": "Stale customer", "mobile": fixture["customer_mobile"], "connection_status": "CONNECTED"}})
        page.unroute(LOOKUP)
        page.wait_for_load_state("networkidle")
        expect(dialog.get_by_text("Stale customer", exact=True)).to_have_count(0)
        expect(dialog.get_by_role("button", name="Search", exact=True)).to_be_enabled()
        dialog.get_by_role("button", name="Search", exact=True).click()
        expect(dialog.get_by_label("Customer name")).to_be_focused()
        check_celebration(dialog, "directory")
        dialog.get_by_label("Customer name").fill("Must not overwrite winner")
        winning = context.request.post(API + "/api/quotations/customers/", headers=headers, data={
            "mobile": new_number, "name": "Winning saved contact", "only_if_new_contact": True,
        })
        assert winning.status == 201, winning.text()
        dialog.get_by_role("button", name="Save customer", exact=True).click()
        expect(dialog.get_by_text("Customer already exists in your contacts", exact=True)).to_be_visible()
        expect(dialog.get_by_text("Winning saved contact", exact=True)).to_be_visible()
        expect(dialog.get_by_label("Customer name")).to_have_count(0)
        page.screenshot(path=str(output / "concurrent-save.png"), full_page=True)
        print("Invalid input, retry, stale lookup and save-race checks passed", flush=True)
        dialog.get_by_role("button", name="Close", exact=True).click()
        expect(dialog).not_to_be_visible()

        page.set_viewport_size({"width": 390, "height": 844})
        dialog = open_form()
        dialog.get_by_label("Mobile number").fill(fixture["customer_mobile"])
        dialog.get_by_role("button", name="Search", exact=True).click()
        expect(dialog.get_by_role("button", name="Open customer", exact=True)).to_be_visible()
        page.screenshot(path=str(output / "existing-mobile.png"), full_page=True)
        assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
        dialog.get_by_role("button", name="Close", exact=True).click()
        page.set_viewport_size({"width": 1440, "height": 1000})
        page.goto(FRONTEND + "/quotations/new-manual")
        page.wait_for_load_state("networkidle")
        page.get_by_role("button", name="New Customer", exact=True).click()
        dialog = page.get_by_role("dialog")
        dialog.get_by_label("Mobile number").fill(fixture["customer_mobile"])
        dialog.get_by_role("button", name="Search", exact=True).click()
        expect(dialog.get_by_role("button", name="Use this customer", exact=True)).to_be_enabled()
        before = len(writes)
        page.screenshot(path=str(output / "quotation-existing.png"), full_page=True)
        dialog.get_by_role("button", name="Use this customer", exact=True).click()
        expect(dialog).not_to_be_visible()
        expect(page.get_by_label("Customer", exact=True)).to_have_value("QA Direct Contact A")
        assert len(writes) == before
        page.get_by_role("button", name="New Customer", exact=True).click()
        dialog = page.get_by_role("dialog")
        dialog.get_by_label("Mobile number").fill("9" + str(randbelow(10**9)).zfill(9))
        dialog.get_by_role("button", name="Search", exact=True).click()
        check_celebration(dialog, "quotation")
        dialog.get_by_role("button", name="Cancel", exact=True).click()
        expect(dialog).not_to_be_visible()
        assert not errors, errors
        print(json.dumps({"result": "PASS", "checks": ["existing opens", "retry", "stale response", "save race", "mobile", "quotation selection"]}), flush=True)
        context.close()
    finally:
        browser.close()
