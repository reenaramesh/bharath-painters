"""Customer 49 UI review. Working-data requests are read-only; tokens stay in memory."""
import argparse
import json
import os
from pathlib import Path
import re
import sys
from urllib.parse import urlsplit
from urllib.request import Request, urlopen
from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser()
parser.add_argument("--verify", action="store_true")
parser.add_argument("--forms-only", action="store_true")
args = parser.parse_args()
OUT = ROOT / "output/customer-detail-review" / ("after" if args.verify else "before")
OUT.mkdir(parents=True, exist_ok=True)
sys.path.insert(0, str(ROOT / "backend"))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
import django
django.setup()
from accounts.models import BharathUser
from rest_framework_simplejwt.tokens import AccessToken

token = str(AccessToken.for_user(BharathUser.objects.get(pk=26)))
user = json.load(urlopen(Request("http://127.0.0.1:8000/api/accounts/me/", headers={"Authorization": "Bearer " + token})))
evidence = {"pages": [], "errors": [], "blocked_writes": []}
with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    context = browser.new_context(service_workers="block")
    context.add_init_script(";".join(f"localStorage.setItem({json.dumps(k)},{json.dumps(v)})" for k,v in {"bharath_access":token,"bharath_user":json.dumps(user)}.items()))
    def read_only(route):
        if urlsplit(route.request.url).path.startswith("/api/") and route.request.method not in {"GET", "HEAD", "OPTIONS"}:
            evidence["blocked_writes"].append(route.request.method + " " + urlsplit(route.request.url).path)
            return route.abort()
        route.continue_()
    context.route("**/api/**", read_only)
    page = context.new_page()
    page.on("dialog", lambda dialog: dialog.accept())
    page.on("pageerror", lambda e: evidence["errors"].append(str(e)))
    page.on("console", lambda m: evidence["errors"].append(m.text) if m.type == "error" else None)
    for width, height in ([] if args.forms_only else [(1440,1000),(768,1024),(390,844),(360,800)]):
        page.set_viewport_size({"width":width,"height":height})
        page.goto("http://localhost:5173/customers/49")
        page.wait_for_load_state("networkidle")
        expect(page.get_by_role("heading", level=1)).to_be_visible()
        page.evaluate("window.scrollTo(0,0)")
        page.screenshot(path=str(OUT / f"customer-{width}.png"), full_page=True)
        overflow = page.evaluate("""() => [...document.querySelectorAll('main *')].filter(e => {
          const r=e.getBoundingClientRect(); return r.width && r.right>innerWidth+1 && getComputedStyle(e).position!=='fixed';
        }).slice(0,12).map(e=>({tag:e.tagName,cls:String(e.className),right:e.getBoundingClientRect().right}))""")
        text=page.locator("main").inner_text()
        (OUT / f"text-{width}.txt").write_text(text,encoding="utf-8")
        page_info={"width":width,"overflow":overflow,"invalid_dates":"Invalid Date" in text,"mojibake":bool(re.search(r"\u00e2[\u0080-\u00bf\u2000-\u20ff]|\ufffd|\u00c2\u00b7",text)),"headings":page.locator("main").get_by_role("heading").all_text_contents()}
        if args.verify:
            page.add_script_tag(path=str(OUT.parent / "axe.min.js"))
            axe=page.evaluate("async()=>await axe.run(document.querySelector('main'),{runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21aa','wcag22aa']}})")
            page_info["accessibility"]=[{"id":v["id"],"impact":v["impact"],"nodes":[n["target"] for n in v["nodes"]]} for v in axe["violations"]]
        for title in ("Properties", "Quotations"):
            summary=page.locator("summary").filter(has=page.get_by_role("heading",name=title,exact=True))
            if summary.count(): summary.click()
        page.screenshot(path=str(OUT / f"expanded-{width}.png"), full_page=True)
        page.get_by_role("button",name="Add follow-up",exact=True).first.click()
        dialog=page.get_by_role("dialog")
        expect(dialog).to_be_visible()
        page_info["dialog"] = dialog.evaluate("e=>({height:e.getBoundingClientRect().height,top:e.getBoundingClientRect().top,bottom:e.getBoundingClientRect().bottom,focusInside:e.contains(document.activeElement)})")
        if args.verify:
            for _ in range(8):
                page.keyboard.press("Tab")
                assert dialog.evaluate("e=>e.contains(document.activeElement)"),"Focus escaped the dialog"
            dialog_axe=page.evaluate("async()=>await axe.run(document.querySelector('dialog[open]'),{runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21aa','wcag22aa']}})")
            page_info["dialog_accessibility"]=[v["id"] for v in dialog_axe["violations"]]
        page.screenshot(path=str(OUT / f"follow-up-{width}.png"),full_page=True)
        page.keyboard.press("Escape")
        page_info["escape_closed"] = not dialog.is_visible()
        if dialog.is_visible(): page.get_by_role("button",name=re.compile("^Close(?: follow-up form)?$")).click()
        if args.verify:
            assert not overflow, page_info
            assert not page_info["invalid_dates"] and not page_info["mojibake"],page_info
            assert page_info["escape_closed"] and page_info["dialog"]["focusInside"],page_info
            assert not page_info["accessibility"] and not page_info["dialog_accessibility"],page_info
        evidence["pages"].append(page_info)
        (OUT / "results.json").write_text(json.dumps(evidence,indent=2),encoding="utf-8")
        print(f"Reviewed {width}px layout and dialog",flush=True)
    if args.verify:
        assert not evidence["errors"],evidence["errors"]
        evidence["real_page_errors"]=list(evidence["errors"])
        evidence["errors"].clear()
        leads=context.request.get("http://localhost:5173/api/quotations/leads/",headers={"Authorization":"Bearer "+token}).json()
        stage_lead=next((lead for lead in leads if any(h["from_stage"] and h["from_stage"]!=h["to_stage"] for h in lead.get("history",[]))),None)
        if stage_lead and not args.forms_only:
            for width in (1440,390):
                page.set_viewport_size({"width":width,"height":1000 if width==1440 else 844})
                page.goto(f"http://localhost:5173/opportunities/{stage_lead['id']}"); page.wait_for_load_state("networkidle")
                expect(page.locator(".lead-stage-transition svg").first).to_be_attached()
                assert not re.search(r"\u00e2[\u0080-\u00bf\u2000-\u20ff]|\ufffd",page.locator("main").inner_text())
                page.screenshot(path=str(OUT / f"stage-history-{width}.png"),full_page=True)
            evidence["stage_history"]="Real lead transitions render SVG arrows without garbled text on desktop and mobile"
        page.set_viewport_size({"width":390,"height":844})
        page.goto("http://localhost:5173/customers/49"); page.wait_for_load_state("networkidle")
        page.get_by_role("link",name="View customer leads",exact=True).click()
        with page.expect_response(lambda r: "/api/quotations/leads/?" in r.url and "customer=49" in r.url):
            page.get_by_role("button",name=re.compile("^Overdue")).click()
        assert "customer=49" in page.url
        page.goto("http://localhost:5173/customers/49"); page.wait_for_load_state("networkidle")
        source = context.request.get("http://localhost:5173/api/quotations/customers/49/", headers={"Authorization":"Bearer "+token}).json()
        fixture = {**source, "follow_ups":[
          {"id":99001,"follow_up_type":"CALL","comment":"QA completed conversation","is_completed":True,"created_at":"2026-10-20T04:30:00Z","follow_up_date":"2026-10-20T04:30:00Z","completed_at":"2026-10-21T05:30:00Z"},
          {"id":99002,"follow_up_type":"CALL","comment":"QA pending conversation","next_action":"Discuss paint colours","is_completed":False,"created_at":"2026-10-22T04:30:00Z","follow_up_date":"2026-10-22T04:30:00Z","next_follow_up":"2026-10-24T04:30:00Z"}]}
        def customer_fixture(route):
            if route.request.method=="GET": return route.fulfill(json=fixture)
            return route.fulfill(status=400,json={"detail":"QA save rejected; please retry."})
        context.route("**/api/quotations/customers/49/", customer_fixture)
        context.route("**/api/quotations/customers/49/follow-ups/", lambda route: route.fulfill(status=400,json={"detail":"QA follow-up rejected; please retry."}))
        page.reload(); page.wait_for_load_state("networkidle")
        expect(page.get_by_text("QA completed conversation",exact=True)).to_be_visible()
        expect(page.get_by_text("QA pending conversation",exact=True)).to_be_visible()
        expect(page.get_by_text(re.compile("Due:.*24 Oct.*10:00"))).to_be_visible()
        assert page.get_by_role("button",name="Mark done",exact=True).count()==1
        page.screenshot(path=str(OUT / "timeline-mobile.png"), full_page=True)
        page.get_by_role("button",name="Edit",exact=True).click()
        dialog=page.get_by_role("dialog")
        dialog.get_by_label("Full name *",exact=True).fill("QA changed name")
        dialog.get_by_label("GSTIN (optional)",exact=True).fill("29ABCDE1234F1Z5")
        with page.expect_request(lambda r: r.method=="PATCH" and r.url.endswith("/customers/49/")) as edited:
            dialog.get_by_role("button",name="Save changes",exact=True).click()
        assert edited.value.post_data_json.get("gst_number")=="29ABCDE1234F1Z5",edited.value.post_data_json
        expect(dialog.get_by_role("alert")).to_contain_text("QA save rejected")
        expect(dialog.get_by_label("Full name *",exact=True)).to_have_value("QA changed name")
        page.keyboard.press("Escape")
        expect(dialog).not_to_be_visible()
        page.get_by_role("button",name="Add follow-up",exact=True).click()
        dialog=page.get_by_role("dialog")
        dialog.get_by_role("textbox",name="Discussion notes",exact=True).fill("QA retained notes")
        dialog.get_by_label("Next follow-up",exact=False).fill("2026-10-24T10:00")
        with page.expect_request(lambda r: r.method=="POST" and r.url.endswith("/customers/49/follow-ups/")) as sent:
            dialog.get_by_role("button",name="Add follow-up",exact=True).click()
        assert sent.value.post_data_json["next_follow_up"]=="2026-10-24T04:30:00.000Z"
        expect(dialog.get_by_role("alert")).to_contain_text("QA follow-up rejected")
        expect(dialog.get_by_role("textbox",name="Discussion notes",exact=True)).to_have_value("QA retained notes")
        page.keyboard.press("Escape")
        expect(dialog).not_to_be_visible()
        state={"failed":True}
        def call_fixture(route):
            return route.fulfill(status=503,json={"detail":"Temporary failure"}) if state["failed"] else route.fulfill(json={"results":[]})
        context.route("**/api/call-inbox/customers/49/events/",call_fixture)
        page.reload(); page.wait_for_load_state("networkidle")
        expect(page.get_by_role("alert")).to_contain_text("Call history could not be loaded.")
        expect(page.get_by_text("No incoming calls have been linked to this customer.",exact=True)).to_have_count(0)
        state["failed"]=False
        page.get_by_role("button",name="Retry call history",exact=True).click()
        expect(page.get_by_text("No incoming calls have been linked to this customer.",exact=True)).to_be_visible()
        evidence["fixture_checks"]=["completed activity preserved","pending due date in India time","edit failure visible inside dialog and input retained","follow-up failure retains notes","India time converted to UTC","customer scoped leads survives queue change","call history failure and retry"]
        evidence["expected_fixture_network_errors"]=[e for e in evidence["errors"] if "400" in e or "503" in e]
        evidence["errors"]=[e for e in evidence["errors"] if e not in evidence["expected_fixture_network_errors"]]
    (OUT / "results.json").write_text(json.dumps(evidence,indent=2),encoding="utf-8")
    print(json.dumps(evidence,indent=2))
    if args.verify: assert not evidence["errors"],evidence["errors"]
    browser.close()
