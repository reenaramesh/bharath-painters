"""Painter UI regressions with isolated API responses; never writes business data."""
import json
from pathlib import Path
import re
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "output/customer-painter-connections/ui"
OUT.mkdir(parents=True, exist_ok=True)
USER = {"id": 99081, "role": "PAINTER", "first_name": "QA Painter", "is_verified": True, "verification_status": "VERIFIED"}
ASSIGNMENT = {"id": 81, "status": "ACCEPTED", "wage_type": "DAILY", "agreed_wage": "750", "schedule": 91,
    "contractor_id": 31, "contractor_name": "QA Business", "contractor_mobile": "+919999999991", "customer_name": "QA Customer",
    "property_name": "QA site", "quotation_number": "QA-QUOTE-81", "start_date": "2026-10-22", "end_date": "2026-10-24",
    "address": "QA site address", "work_scope": [], "can_view_project": True}
EARNINGS = {"earning_type":"MARKETPLACE","employee_name":"QA Painter","employee_code":"BP-P-QA","month":"2026-10",
    "salary_basis":"ASSIGNMENT","salary_amount":0,"earned_amount":1500,"attendance_earning":1500,"bonus_total":0,
    "payable_days":"2","overtime_hours":"0","bonuses":[],"attendance":[{"date":"2026-10-22","units":"2","earning":"1500","overtime_hours":"0","status":"COMPLETED"}]}

with sync_playwright() as p:
    browser=p.chromium.launch(headless=True)
    context=browser.new_context(service_workers="block",viewport={"width":390,"height":844})
    context.add_init_script("localStorage.setItem('bharath_access','qa');localStorage.setItem('bharath_user',"+json.dumps(json.dumps(USER))+");")
    state={"work_order_fail":True,"schedules_fail":False,"marketplace":True}
    def api(route):
        path=urlsplit(route.request.url).path
        if not path.startswith("/api/"): return route.continue_()
        if path=="/api/accounts/me/": return route.fulfill(json=USER)
        if path=="/api/accounts/menu-visibility/": return route.fulfill(json={})
        if path=="/api/jobs/my-assignments/":
            return route.fulfill(status=503,json={"detail":"Temporary failure"}) if state["schedules_fail"] else route.fulfill(json=[ASSIGNMENT,{**ASSIGNMENT,"id":82,"status":"DECLINED","can_view_project":False,"customer_name":"HIDDEN CUSTOMER","address":"HIDDEN SITE","property_name":"HIDDEN PROPERTY"}])
        if path=="/api/outsourcing/work-orders/my-assignments/":
            return route.fulfill(status=503,json={"detail":"Temporary failure"}) if state["work_order_fail"] else route.fulfill(json=[])
        if path=="/api/jobs/my-in-house-employment/":
            if state["marketplace"]:return route.fulfill(status=404,json={"detail":"No active employment"})
            return route.fulfill(json={"membership_id":77,"contractor_id":31,"contractor_name":"QA Business","attendance":[{"id":1,"date":"2026-10-22","status":"PRESENT","approval_status":"APPROVED"}],"employments":[{"membership_id":77,"contractor_name":"QA Business"}]})
        if path=="/api/jobs/my-in-house-earnings/":return route.fulfill(json=EARNINGS)
        if path.endswith("/notifications/"):return route.fulfill(json={"results":[],"unread_count":0})
        if route.request.method!="GET":raise AssertionError((path,"Unexpected mutation"))
        return route.fulfill(json=[])
    context.route("**/api/**",api)
    page=context.new_page();errors=[];page.on("pageerror",lambda e:errors.append(str(e)))
    page.goto("http://localhost:5173/painter-assignments");page.wait_for_load_state("networkidle")
    expect(page.get_by_text("Contractor work orders could not be loaded.",exact=True)).to_be_visible()
    expect(page.get_by_text("QA-QUOTE-81 | QA site",exact=True)).to_be_visible()
    expect(page.get_by_text("HIDDEN CUSTOMER",exact=False)).to_have_count(0)
    expect(page.get_by_text("HIDDEN SITE",exact=False)).to_have_count(0)
    expect(page.get_by_text("HIDDEN PROPERTY",exact=False)).to_have_count(0)
    state["work_order_fail"]=False
    page.get_by_role("button",name="Retry contractor work orders",exact=True).click()
    expect(page.get_by_text("No contractor work orders are assigned to you.",exact=True)).to_be_visible()
    for width in (360,390,768,1440):
        page.set_viewport_size({"width":width,"height":950})
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
        assert page.get_by_role("group",name="Filter painting schedule assignments").get_by_role("button").evaluate_all("es=>es.every(e=>e.scrollWidth<=e.clientWidth+1)")
        page.screenshot(path=str(OUT/f"assignments-{width}.png"),full_page=True,animations="disabled")
    state["schedules_fail"]=True
    page.reload();page.wait_for_load_state("networkidle")
    expect(page.get_by_text("Painting schedules could not be loaded.",exact=True)).to_be_visible()
    expect(page.get_by_text("No contractor work orders are assigned to you.",exact=True)).to_be_visible()
    state["schedules_fail"]=False
    page.get_by_role("button",name="Retry painting schedules",exact=True).click()
    expect(page.get_by_text("QA-QUOTE-81 | QA site",exact=True)).to_be_visible()
    state["marketplace"]=False
    page.reload();page.wait_for_load_state("networkidle")
    assert not re.search(r"\u00c2\u00b7|\ufffd",page.locator("main").inner_text())
    state["marketplace"]=True
    page.goto("http://localhost:5173/in-house-earnings");page.wait_for_load_state("networkidle")
    expect(page.get_by_role("heading",name="Assignment earnings",exact=True)).to_be_visible()
    expect(page.get_by_text("\u20b91,500",exact=True).first).to_be_visible()
    expect(page.get_by_text("Salary:",exact=False)).to_have_count(0)
    expect(page.get_by_role("link",name="Leaves",exact=True)).to_have_count(0)
    expect(page.get_by_role("link",name="Attendance",exact=True)).to_have_count(0)
    for width in (360,390,768,1440):
        page.set_viewport_size({"width":width,"height":950})
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
        assert not re.search(r"\u00c2\u00b7|\ufffd",page.locator("main").inner_text())
        page.screenshot(path=str(OUT/f"freelance-earnings-{width}.png"),full_page=True,animations="disabled")
    assert not errors,errors
    (OUT/"results.json").write_text(json.dumps({"result":"PASS","widths":[360,390,768,1440],"checks":["independent panel failures and retries","restricted project redaction","readable filters","employee separators","freelance wording and navigation"],"page_errors":errors},indent=2))
    browser.close()
print("PASS painter UI panels, access presentation and earnings at four widths")
