"""Check the exported Expo UI with synthetic API data; no server or business writes."""
from pathlib import Path
from urllib.parse import urlparse, parse_qs, unquote
from datetime import date, timedelta
import json
import mimetypes
from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "output/workflow-connections"
WEB = OUT / "wage-mobile-web"
month = date.today().strftime("%Y-%m")
previous = (date.today().replace(day=1) - timedelta(days=1)).strftime("%Y-%m")
requests, errors = [], []
failed = False
headers = {"Access-Control-Allow-Origin": "http://localhost:8081", "Access-Control-Allow-Headers": "authorization,content-type", "Access-Control-Allow-Methods": "GET,POST,OPTIONS"}

def respond(route):
    global failed
    url = urlparse(route.request.url)
    if url.port == 8081:
        path = (WEB / unquote(url.path).lstrip("/")).resolve()
        assert path.is_relative_to(WEB.resolve())
        if not path.is_file():
            path = WEB / "index.html"
        route.fulfill(body=path.read_bytes(), content_type=mimetypes.guess_type(path)[0] or "application/octet-stream")
        return
    assert url.hostname == "127.0.0.1" and url.port == 8000, f"Unexpected external request: {url.scheme}://{url.netloc}{url.path}"
    if route.request.method == "OPTIONS":
        route.fulfill(status=204, headers=headers)
        return
    data = []
    if url.path.endswith("/accounts/login/"):
        data = {"access": "qa-only", "refresh": "qa-only", "user": {"id": 1, "role": "CONTRACTOR", "first_name": "QA", "is_verified": True, "verification_status": "VERIFIED"}}
    elif url.path.endswith("/accounts/menu-visibility/"):
        data = {"CONTRACTOR": []}
    elif url.path.endswith("/contractor-crm/dashboard/"):
        data = {"contractor_name": "QA", "profile_completion": {"percent": 100, "missing": []}, "counts": {key: 0 for key in ("customers", "properties", "quotations", "quotation_value", "active_leads", "invoices", "due_tasks", "unread_messages", "site_visits", "new_requests")}, **{key: [] for key in ("recent_customers", "recent_quotations", "tasks", "site_visits", "pipeline")}}
    elif url.path.endswith("/jobs/wage-register/"):
        selected = parse_qs(url.query)["month"][0]
        requests.append(selected)
        if selected == previous and not failed:
            failed = True
            route.fulfill(status=503, json={"detail": "Payroll temporarily unavailable"}, headers=headers)
            return
        values = dict(earned_days="20", base_wage="10000", overtime_hours="4", overtime_pay="250", bonus_total="500", gross_earnings="10750", advances_total="1000", payments_total="2000", net_payable="7750")
        data = {"month": selected, "employees": [{"membership_id": 1, "employee_name": "Sample Employee", "employee_code": "QA-001", "salary_basis": "MONTHLY", "salary_amount": "15000", "hourly_rate": "62.50", **values}], "totals": {"total_earned_days": "20", "total_base_wage": "10000", "total_overtime_hours": "4", "total_overtime_pay": "250", "total_bonus": "500", "total_gross": "10750", "total_advances": "1000", "total_payments": "2000", "total_net_payable": "7750"}}
    elif url.path.endswith("/accounts/contractor-profile/") or url.path.endswith("/accounts/profile-card/"):
        data = {}
    route.fulfill(json=data, headers=headers)

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    page = browser.new_page(viewport={"width": 390, "height": 844})
    page.route("**/*", respond)
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.goto("http://localhost:8081/login")
    page.get_by_role("textbox", name="Mobile number or verified email", exact=True).fill("qa-only")
    page.get_by_label("Password", exact=True).fill("qa-only")
    page.get_by_role("button", name="Sign in", exact=True).click()
    page.get_by_text("More", exact=True).click()
    page.get_by_role("button", name="Wage Register", exact=True).click()
    expect(page.get_by_text("Monthly Wage Register", exact=True)).to_be_visible()
    expect(page.get_by_text(f"Totals for {month}", exact=True)).to_be_visible()
    expect(page.get_by_role("button", name="Next month", exact=True)).to_be_disabled()
    assert requests == [month], requests
    expect(page.get_by_text("MONTHLY · ₹15000/month · OT: ₹62.50/hr", exact=True)).to_be_visible()
    for width in (360, 390, 430, 768, 1440):
        page.set_viewport_size({"width": width, "height": 1000})
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        page.screenshot(path=str(OUT / f"wage-register-{width}.png"), full_page=True)
    page.get_by_role("button", name="Previous month", exact=True).click()
    expect(page.get_by_text("Could not load", exact=True)).to_be_visible()
    expect(page.get_by_role("button", name="Retry", exact=True)).to_be_visible()
    expect(page.get_by_text(f"Totals for {month}", exact=True)).to_have_count(0)
    page.get_by_role("button", name="Retry", exact=True).click()
    expect(page.get_by_text(f"Totals for {previous}", exact=True)).to_be_visible()
    page.get_by_role("button", name="Next month", exact=True).click()
    expect(page.get_by_text(f"Totals for {month}", exact=True)).to_be_visible()
    assert requests == [month, previous, previous, month], requests
    assert errors == [], errors
    browser.close()
print("PASS: More > Wage Register, one aggregate fetch, month navigation, error/retry, salary units, five widths, no JavaScript errors. Synthetic API; no real login or business writes.")
