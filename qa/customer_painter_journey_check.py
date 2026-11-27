"""Real API and native Playwright walkthrough; disposable QA server only."""
import json
import re
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
API, WEB = "http://127.0.0.1:8007", "http://127.0.0.1:5173"
fixture = json.loads((ROOT / "backend/.qa-temp/customer-painter-fixtures.json").read_text())
OUT = ROOT / "output/customer-painter-connections/journey"
OUT.mkdir(parents=True, exist_ok=True)
records, run = fixture["records"], fixture["run"]

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    contexts, pages, headers, errors, checks = {}, {}, {}, [], []
    try:
        for label, account in fixture["accounts"].items():
            context = browser.new_context(service_workers="block", viewport={"width":1440,"height":1000})
            response = context.request.post(API+"/api/accounts/login/", data=account)
            assert response.ok, (label, response.status, response.text())
            session = response.json()
            headers[label] = {"Authorization":"Bearer "+session["access"]}
            context.add_init_script(";".join(f"localStorage.setItem({json.dumps(k)}, {json.dumps(v)})" for k,v in {
                "bharath_access":session["access"], "bharath_refresh":session["refresh"], "bharath_user":json.dumps(session["user"])}.items()))
            def forward(route):
                url = urlsplit(route.request.url)
                route.continue_(url=API+url.path+("?"+url.query if url.query else "")) if url.path.startswith("/api/") else route.continue_()
            context.route("**/api/**", forward)
            contexts[label] = context
            page = context.new_page()
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.on("dialog", lambda dialog: dialog.accept())
            pages[label] = page

        def get(label, path):
            response = contexts[label].request.get(API+"/api/"+path, headers=headers[label])
            assert response.ok, (label,path,response.status,response.text())
            return response.json()

        for label in ("a","b"):
            schedules = get(label,"jobs/work-schedules/")
            row = next(x for x in schedules if x["id"]==records[label]["schedule"])
            assert row["customer"]==f"{label.upper()} private client {run}"
            assert all(x["id"]!=records["b" if label=="a" else "a"]["schedule"] for x in schedules)
        assert get("employee","jobs/my-assignments/")[0]["customer_name"]==f"B private client {run}"
        customer_quotes = get("customer","quotations/customer-portal/quotations/")
        if isinstance(customer_quotes,dict): customer_quotes=customer_quotes.get("results",[])
        assert {records[x]["quote"] for x in ("a","b")} <= {x["id"] for x in customer_quotes}
        checks.append("One customer sees both businesses; contractor and painter names stay private to the issuing business")

        # Real employee self-check-in, contractor approval and unchanged payroll.
        employee = pages["employee"]
        employee.goto(WEB+"/painter-assignments"); employee.wait_for_load_state("networkidle")
        with employee.expect_response(lambda r: "/attendance/" in r.url and r.request.method=="POST") as checkin:
            employee.get_by_role("button",name="Submit today's attendance",exact=True).click()
        assert checkin.value.ok,checkin.value.text()
        expect(employee.get_by_text("Attendance submitted. Your contractor must approve it before it contributes to earnings.",exact=True)).to_be_visible()
        employment = get("employee","jobs/my-in-house-employment/")
        attendance = next(x for x in employment["attendance"] if x["date"]==fixture["today"])
        assert attendance["approval_status"]=="PENDING"
        response = contexts["b"].request.post(API+f"/api/jobs/in-house-applicators/{fixture['member']}/attendance/{attendance['id']}/review/",
            headers=headers["b"],data={"decision":"APPROVED"})
        assert response.ok, response.text()
        assert float(response.json()["earning_amount"])==700
        assert get("employee","jobs/my-in-house-earnings/")["earning_type"]=="IN_HOUSE"
        freelance = get("freelance","jobs/my-in-house-earnings/")
        assert freelance["earning_type"]=="MARKETPLACE" and float(freelance["attendance_earning"])==1500
        checks.append("Employee attendance requires contractor approval and posts 700; freelance agreed earnings remain 1500")

        # Actual screens at every agreed width, including loaded images.
        routes = {"b":["/customers/"+str(fixture["customer"]),"/work-schedules","/work-photos"],
            "customer":["/work-schedules","/work-photos"],
            "employee":["/painter-assignments","/in-house-earnings"],
            "freelance":["/painter-assignments","/in-house-earnings","/job-activity?section=HISTORY"]}
        screen_count=0
        for label, paths in routes.items():
            page=pages[label]
            for path in paths:
                page.goto(WEB+path);page.wait_for_load_state("networkidle")
                for width in (360,390,768,1440):
                    page.set_viewport_size({"width":width,"height":1000 if width>=768 else 844})
                    page.evaluate("window.scrollTo(0,0)")
                    expect(page.locator("h1")).to_be_visible()
                    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"),(label,path,width)
                    text=page.locator("main").inner_text()
                    assert not re.search("\u00c2\u00b7|\u00e2\u20ac|\ufffd",text),(label,path)
                    if label in ("employee","freelance"):
                        assert f"A private client {run}" not in text
                        if path=="/in-house-earnings" and label=="freelance":
                            expect(page.get_by_role("heading",name="Assignment earnings",exact=True)).to_be_visible()
                            assert "Salary:" not in text
                            expect(page.get_by_text("\u20b91,500",exact=True).first).to_be_visible()
                        if path=="/in-house-earnings" and label=="employee":
                            expect(page.get_by_text("Salary: \u20b9700 / Daily wage",exact=True)).to_be_visible()
                            expect(page.get_by_text("\u20b9700",exact=True).first).to_be_visible()
                    if path=="/work-photos":
                        image=page.locator('img[src*="/api/jobs/work-photos/"]').first
                        expect(image).to_be_visible()
                        expect(image).to_have_js_property("complete",True)
                        assert image.evaluate("img=>img.naturalWidth>0")
                        if width==390:
                            with page.expect_response(lambda r: urlsplit(r.url).path=="/api/jobs/work-photos/") as refresh:
                                page.evaluate("window.dispatchEvent(new Event('focus'))")
                            assert refresh.value.ok
                    slug=path.split("?")[0].strip("/").replace("/","-")
                    page.screenshot(path=str(OUT/f"{label}-{slug}-{width}.png"),full_page=True,animations="disabled")
                    screen_count+=1
        checks.append(f"{screen_count} real screens across contractor, customer, employee and freelance roles at 360/390/768/1440px")

        # Both remaining participants finish; a declined worker must not block.
        for label in ("employee","freelance"):
            page=pages[label];page.goto(WEB+"/painter-assignments");page.wait_for_load_state("networkidle")
            with page.expect_response(lambda r: f"my-assignments/{records[label]['assignment']}/progress/" in r.url and r.request.method=="POST") as result:
                page.get_by_role("button",name="Complete",exact=True).click()
            assert result.value.ok,result.value.text()
            page.wait_for_load_state("networkidle")
            current=next(x for x in get("b","jobs/work-schedules/") if x["id"]==records["b"]["schedule"])
            assert current["status"]==("IN_PROGRESS" if label=="employee" else "COMPLETED")
        lead=get("b",f"quotations/leads/{records['b']['lead']}/")
        assert lead["stage"]=="COMPLETED" and not lead["is_closed"] and lead["payment_status"]=="INVOICE_NOT_RAISED"
        assert get("customer",f"quotations/customer-portal/quotations/{records['b']['quote']}/")["status"]=="COMPLETED"
        checks.append("Both participating painters finish; declined painter excluded; schedule/quotation/lead complete and unpaid lead stays open")

        declined=get("declined","jobs/my-assignments/")[0]
        assert not declined["can_view_project"] and not declined["customer_name"] and not declined["address"]
        assert get("declined","jobs/work-photos/")["results"]==[]
        assert any(x["id"]==f"assignment-{records['declined']['assignment']}" for x in get("declined","jobs/activity/")["results"])
        assert get("declined","jobs/my-in-house-earnings/")["earning_type"]=="MARKETPLACE"
        for label in ("declined","unassigned"):
            assert get(label,"jobs/applicator-dashboard/")["counts"]["active_contractors"]==0
        forbidden=contexts["a"].request.get(API+f"/api/quotations/leads/{records['b']['lead']}/",headers=headers["a"])
        assert forbidden.status==404
        checks.append("Declined painter retains own history/earnings, loses project/photos/actions; unassigned count zero; foreign lead denied")
        assert not errors,errors
        result={"result":"PASS","run":run,"checks":checks,"screens":screen_count,"widths":[360,390,768,1440]}
        (OUT/"results.json").write_text(json.dumps(result,indent=2),encoding="utf-8")
        print(json.dumps(result),flush=True)
    except Exception:
        for label,page in pages.items():
            page.screenshot(path=str(OUT/f"failure-{label}.png"),full_page=True)
        raise
    finally:
        for context in contexts.values(): context.close()
        browser.close()
