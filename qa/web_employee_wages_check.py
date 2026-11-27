"""Verify the existing frontend-folder payroll UI with synthetic API responses."""
from pathlib import Path
from urllib.parse import urlparse, parse_qs, unquote
import json
import mimetypes
import re
import sys
from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "output/workflow-connections"
WEB = ROOT / "frontend/dist"
errors, reads, writes = [], [], []
fail = False
user = {"id": 1, "role": "CONTRACTOR", "first_name": "QA", "is_verified": True, "verification_status": "VERIFIED", "preferred_language": "en"}
employee = {"membership_id": 7, "name": "Wage QA Employee", "employee_code": "QA-007", "mobile": "9000000007", "job_title": "Painter", "trade": "Painter", "is_active": True, "salary_basis": "DAILY", "salary_amount": "600", "attendance": [], "ledger": [], "custom_fields": {}, "payroll_summary": {"earned_days": "1.5", "day_wage": None, "day_wage_varies": True, "total": "800", "bonus_total": "200", "leave_days": 1}, "total_earnings": "800", "total_paid": "0", "balance": "800", "weekly_earning": "0"}

def route_request(route):
    url = urlparse(route.request.url)
    if url.path.startswith("/api/"):
        path = url.path.split("/api", 1)[1]
        if route.request.method != "GET":
            writes.append(path)
        data = {}
        if path == "/accounts/me/":
            data = user
        elif path == "/jobs/in-house-applicators/":
            query = parse_qs(url.query)
            reads.append(query)
            if fail and query.get("month") == ["2026-09"]:
                route.fulfill(status=400, json={"detail": "Payroll test temporarily unavailable"}, headers={"Access-Control-Allow-Origin": "*"})
                return
            data = [] if query.get("month") == ["2026-08"] else [employee]
        elif path == "/jobs/in-house-applicators/7/history/":
            data = {"profile_changes": [], "salary_changes": []}
        elif path == "/jobs/in-house-applicators/7/":
            data = {**employee, "ledger": [{"id": 1, "date": "2026-10-01", "entry_type": "EARNING", "amount": "800", "note": "Approved attendance"}]}
            if parse_qs(url.query).get("wage_year"):
                summary = {"days_worked": "1.5", "earning": "800", "overtime_hours": "2", "advance_deduction": "0", "adjustments": "0", "total_earning": "800"}
                data["wage_year_summary"] = {"year": 2026, "months": [{"month": "2026-10", "adjustment_entries": [], **summary}], "totals": summary}
        elif path == "/jobs/in-house-employee-fields/":
            data = []
        route.fulfill(json=data, headers={"Access-Control-Allow-Origin": "*"})
        return
    if url.hostname not in ("localhost", "127.0.0.1"):
        route.abort()
        return
    if "--live" in sys.argv:
        route.continue_()
        return
    path = (WEB / unquote(url.path).lstrip("/")).resolve()
    assert path.is_relative_to(WEB.resolve())
    if not path.is_file():
        path = WEB / "index.html"
    route.fulfill(body=path.read_bytes(), content_type=mimetypes.guess_type(path)[0] or "application/octet-stream")

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    context = browser.new_context(viewport={"width": 390, "height": 844}, service_workers="block")
    context.route("**/*", route_request)
    context.add_init_script("localStorage.setItem('bharath_user'," + json.dumps(json.dumps(user)) + "); localStorage.setItem('bharath_access','qa-only');")
    page = context.new_page()
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.goto("http://localhost:5174/in-house-applicators?month=2026-10")
    nav = page.get_by_role("navigation", name="Employee quick actions", exact=True)
    try:
        expect(nav).to_be_visible(timeout=20000)
    except Exception:
        print("UI diagnostics:", page.url, errors, page.locator("body").inner_text()[:1800], flush=True)
        raise
    nav.get_by_role("link", name="Wages", exact=True).click()
    expect(page.get_by_role("heading", name="Monthly wage register", exact=True)).to_be_visible()
    page.get_by_label("Month and year", exact=True).fill("2026-10")
    row = page.get_by_role("row").filter(has_text="Wage QA Employee")
    expect(row).to_contain_text("1.5")
    expect(row).to_contain_text("Varies")
    expect(row).to_contain_text("₹800")
    expect(row.get_by_role("link", name="Wage QA Employee", exact=True)).to_have_attribute("href", "/in-house-applicators/7?section=wages&month=2026-10")
    search = page.get_by_role("searchbox", name="Search employees", exact=True)
    search.fill("missing person")
    expect(page.get_by_text("No employee matches that name or ID.", exact=True)).to_be_visible()
    search.fill("QA-007")
    expect(row).to_be_visible()
    search.fill("")
    for width in (360, 390, 430, 768, 1440):
        page.set_viewport_size({"width": width, "height": 1000})
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
        page.screenshot(path=str(OUT / f"web-wages-{width}.png"), full_page=True)
    fail = True
    page.get_by_label("Month and year", exact=True).fill("2026-09")
    expect(page.get_by_role("alert")).to_contain_text("Payroll test temporarily unavailable")
    expect(page.get_by_text("Wage QA Employee", exact=True)).to_have_count(0)
    fail = False
    page.get_by_role("button", name="Retry", exact=True).click()
    expect(row).to_be_visible()
    page.get_by_label("Month and year", exact=True).fill("2026-08")
    expect(page.get_by_text("No employee records for this contractor.", exact=True)).to_be_visible()
    page.get_by_label("Month and year", exact=True).fill("2026-10")
    page.get_by_role("link", name="Wage QA Employee", exact=True).click()
    expect(page).to_have_url(re.compile(r"/in-house-applicators/7\?section=wages&month=2026-10$"))
    expect(page.get_by_role("heading", name="Wage summary", exact=True)).to_be_visible()
    expect(page.get_by_label("Wage summary month", exact=True)).to_have_value("2026-10")
    page.get_by_role("button", name="Year", exact=True).click()
    yearly = page.get_by_role("table", name="Yearly employee wage summary for 2026", exact=True)
    expect(yearly).to_be_visible()
    expect(yearly.get_by_role("row").filter(has_text="Year total")).to_contain_text("₹800")
    assert any(q.get("payroll") == ["1"] and q.get("month") == ["2026-10"] for q in reads)
    assert not writes, writes
    assert not errors, errors
    browser.close()
print("PASS: existing frontend employee Wages navigation, base totals, name/ID search, month change, empty/error/retry, detail month preservation, five widths, zero JavaScript errors or writes. Synthetic API data.")
