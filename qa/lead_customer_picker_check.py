"""Native Playwright checks for separate find/add lead customer actions.

All API responses are isolated fixtures; no working records are changed.
"""
import json
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "output/lead-customer-picker"
OUT.mkdir(parents=True, exist_ok=True)
USER = {"id": 99931,"role":"CONTRACTOR","first_name":"QA Contractor","is_verified":True,"verification_status":"VERIFIED"}
CONTACT = {"id":71,"name":"Shiva Ram","mobile":"+919086543214","connection_status":"CONNECTED","account_status":"ACTIVE"}
CONTACTS = [CONTACT,
    {"id":72,"name":"Anita Kumar","mobile":"9845012345","connection_status":"CONNECTED"},
    {"id":73,"name":"Blocked contact","mobile":"+919999999993","connection_status":"BLOCKED"},
    {"id":74,"name":"Disabled account","mobile":"+919999999994","connection_status":"CONNECTED","account_status":"DISABLED"}]

with sync_playwright() as p:
    browser=p.chromium.launch(headless=True)
    context=browser.new_context(service_workers="block",viewport={"width":1440,"height":1000})
    context.add_init_script("localStorage.setItem('bharath_access','qa');localStorage.setItem('bharath_user',"+json.dumps(json.dumps(USER))+");")
    state={"fail":False,"empty":False,"restricted_after_load":False,"writes":[],"list_calls":0,"hold_list":True,"hold_detail":False}
    pending_lists,pending_details=[],[]
    def api(route):
        req=route.request;path=urlsplit(req.url).path
        if not path.startswith("/api/"):return route.continue_()
        if path=="/api/accounts/me/":return route.fulfill(json=USER)
        if path=="/api/accounts/contractor-profile/":return route.fulfill(json={"company_name":"QA Painting","is_verified":True})
        if path=="/api/quotations/customers/" and req.method=="GET":
            state["list_calls"]+=1
            assert "include_saved=1" in req.url
            if state["hold_list"]:pending_lists.append(route);return
            return route.fulfill(status=503,json={"detail":"Temporary failure"}) if state["fail"] else route.fulfill(json=[] if state["empty"] else CONTACTS)
        if path=="/api/quotations/customers/71/":
            if state["hold_detail"]:pending_details.append(route);return
            return route.fulfill(json={**CONTACT,"connection_status":"DISCONNECTED"} if state["restricted_after_load"] else CONTACT)
        if path=="/api/quotations/customers/lookup-contact/":
            return route.fulfill(json={"state":"NEW","normalized_mobile":"+919087654312"})
        if path=="/api/quotations/customers/" and req.method=="POST":
            state["writes"].append(req.post_data_json)
            return route.fulfill(status=201,json={"id":75,"name":"New Client","mobile":"+919087654312","connection_status":"CONNECTED"})
        if path=="/api/quotations/leads/":return route.fulfill(json=[{"id":81,"title":"Existing interior enquiry","reference_no":"QA-LEAD-81","source":"REFERRAL"}])
        if path.endswith("/notifications/"):return route.fulfill(json={"results":[],"unread_count":0})
        if req.method!="GET":raise AssertionError((req.method,path))
        return route.fulfill(json=[])
    context.route("**/api/**",api)
    page=context.new_page();errors=[]
    page.on("pageerror",lambda error:errors.append(str(error)))
    try:
        page.goto("http://localhost:5173/opportunities/new");page.wait_for_load_state("networkidle")
        expect(page.get_by_role("heading",name="New lead",exact=True)).to_be_visible()
        expect(page.get_by_role("button",name="Find or add customer",exact=True)).to_have_count(0)
        find=page.get_by_role("button",name="Find customer",exact=True)
        add=page.get_by_role("button",name="Add customer",exact=True)
        expect(find).to_be_visible();expect(add).to_be_visible()
        with page.expect_request(lambda r:urlsplit(r.url).path=="/api/quotations/customers/"):
            find.click()
        dialog=page.get_by_role("dialog",name="Find customer",exact=True)
        expect(dialog.get_by_text("Loading contacts...",exact=True)).to_be_visible()
        expect(dialog.get_by_label("Search saved contacts",exact=True)).to_be_disabled()
        state["hold_list"]=False
        for pending in pending_lists:pending.fulfill(json=CONTACTS)
        expect(dialog).to_be_visible();expect(dialog.get_by_text("Shiva Ram",exact=True)).to_be_visible()
        expect(dialog.get_by_label("Customer name",exact=True)).to_have_count(0)
        search=dialog.get_by_label("Search saved contacts",exact=True)
        search.fill("shiva");expect(dialog.get_by_text("Anita Kumar",exact=True)).to_have_count(0)
        search.fill("9086543214");expect(dialog.get_by_text("Shiva Ram",exact=True)).to_be_visible()
        search.fill("+91 90865 43214");expect(dialog.get_by_text("Shiva Ram",exact=True)).to_be_visible()
        search.fill("nobody");expect(dialog.get_by_text("No contacts match your search.",exact=True)).to_be_visible()
        dialog.get_by_role("button",name="Clear search",exact=True).click()
        expect(dialog.get_by_role("button",name="Use Blocked contact, +919999999993",exact=True)).to_be_disabled()
        expect(dialog.get_by_role("button",name="Use Disabled account, +919999999994",exact=True)).to_be_disabled()
        for width in (360,390,768,1440):
            page.set_viewport_size({"width":width,"height":844 if width<768 else 1000})
            expect(dialog).to_be_visible()
            assert dialog.evaluate("e=>e.scrollWidth<=e.clientWidth"),width
            page.screenshot(path=str(OUT/f"find-{width}.png"),full_page=True)
        page.keyboard.press("Escape");expect(dialog).not_to_be_visible();expect(find).to_be_focused()
        find.press("Enter");expect(dialog).to_be_visible()
        state["hold_detail"]=True
        with page.expect_request(lambda r:urlsplit(r.url).path=="/api/quotations/customers/71/"):
            dialog.get_by_role("button",name="Use Shiva Ram, +919086543214",exact=True).click()
        expect(dialog.get_by_text("Opening customer...",exact=True)).to_be_visible()
        page.keyboard.press("Escape");expect(dialog).not_to_be_visible()
        state["hold_detail"]=False
        for pending in pending_details:pending.fulfill(json=CONTACT)
        expect(page.get_by_role("heading",name="2. What service do they need?",exact=True)).to_have_count(0)
        find.press("Enter");expect(dialog).to_be_visible()
        dialog.get_by_role("button",name="Use Shiva Ram, +919086543214",exact=True).click()
        expect(dialog).not_to_be_visible()
        expect(page.get_by_text("Shiva Ram",exact=True)).to_be_visible()
        expect(page.get_by_text("Existing interior enquiry",exact=True)).to_be_visible()
        assert not state["writes"]
        page.get_by_role("button",name="Change customer",exact=True).click();expect(dialog).to_be_visible()
        state["restricted_after_load"]=True
        dialog.get_by_role("button",name="Use Shiva Ram, +919086543214",exact=True).click()
        expect(dialog.get_by_role("alert")).to_contain_text("unavailable")
        expect(dialog).to_be_visible()
        state["restricted_after_load"]=False
        page.keyboard.press("Escape")
        page.reload();page.wait_for_load_state("networkidle")
        state["fail"]=True
        page.get_by_role("button",name="Find customer",exact=True).click()
        expect(dialog.get_by_text("Contacts could not be loaded.",exact=True)).to_be_visible()
        state["fail"]=False
        dialog.get_by_role("button",name="Retry contacts",exact=True).click()
        expect(dialog.get_by_text("Shiva Ram",exact=True)).to_be_visible()
        page.keyboard.press("Escape")
        state["empty"]=True
        page.get_by_role("button",name="Find customer",exact=True).click()
        expect(dialog.get_by_text("No saved customers yet.",exact=True)).to_be_visible()
        dialog.get_by_role("button",name="Add customer",exact=True).click()
        new_dialog=page.get_by_role("dialog",name="Add customer",exact=True)
        expect(new_dialog).to_be_visible();expect(dialog).not_to_be_visible()
        new_dialog.get_by_label("Mobile number",exact=True).fill("9087654312")
        new_dialog.get_by_role("button",name="Search",exact=True).click()
        expect(new_dialog.get_by_text("New client!",exact=True)).to_be_visible()
        expect(new_dialog.get_by_label("Customer name",exact=True)).to_be_focused()
        assert new_dialog.get_by_text("New client!",exact=True).bounding_box()["y"] < new_dialog.get_by_label("Mobile number",exact=True).bounding_box()["y"]
        new_dialog.get_by_label("Customer name",exact=True).fill("New Client")
        new_dialog.get_by_role("button",name="Save customer",exact=True).click()
        expect(new_dialog).not_to_be_visible()
        expect(page.get_by_text("New Client",exact=True)).to_be_visible()
        assert len(state["writes"])==1 and state["writes"][0]["only_if_new_contact"] is True
        page.reload();page.wait_for_load_state("networkidle")
        page.get_by_role("button",name="Add customer",exact=True).click()
        expect(new_dialog.get_by_label("Mobile number",exact=True)).to_be_visible()
        assert not errors,errors
        result={"result":"PASS","widths":[360,390,768,1440],"checks":["separate find/add actions","saved list and name/normalised-phone filter","selection and existing enquiries","restricted/disabled contacts","fresh detail restriction check","keyboard close and focus return","empty/loading/retry states","phone-first add and celebration preserved","one save only"],"page_errors":errors}
        (OUT/"results.json").write_text(json.dumps(result,indent=2),encoding="utf-8")
        print(json.dumps(result),flush=True)
    except Exception:
        print(json.dumps({"page_errors":errors,"url":page.url}),flush=True)
        page.screenshot(path=str(OUT/"failure.png"),full_page=True)
        raise
    finally:
        context.close();browser.close()
