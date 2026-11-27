"""Real local API + React checks using only the disposable schedule fixture."""
import json
from pathlib import Path
import re
from uuid import uuid4
from playwright.sync_api import sync_playwright, expect

root = Path(__file__).resolve().parents[1]
metadata = json.loads((root / "backend/.qa-temp/schedule-browser-session.json").read_text())
screens = root / "docs/previews/stitch-schedule-work-2026-10-26"
screens.mkdir(parents=True, exist_ok=True)
base = "http://127.0.0.1:5178"
private_note = "PRIVATE-BROWSER-NOTE-" + uuid4().hex[:8]


def open_as(browser, role, width, quotation="STEPS-TEST", line_title="Living room walls"):
    context = browser.new_context(viewport={"width":width,"height":1000})
    context.add_init_script("const session=" + json.dumps(metadata["sessions"][role]) + ";" + """(() => {
      localStorage.setItem('bharath_user', JSON.stringify(session.user));
      localStorage.setItem('bharath_access', session.access);
      localStorage.setItem('bharath_refresh', session.refresh);
    })();""")
    page = context.new_page()
    page.goto(base + "/work-schedules", wait_until="domcontentloaded", timeout=60000)
    record = page.locator("article").filter(has=page.get_by_role("heading", name=quotation, exact=True))
    record.get_by_role("button", name="View details", exact=True).click()
    page.get_by_text("Work items & progress", exact=True).click()
    expect(page.get_by_text(line_title, exact=True)).to_be_visible()
    line = page.locator("details.swi-line").first
    if line.get_attribute("open") is None:
        line.locator("summary").first.click()
    return context, page


with sync_playwright() as runner:
    browser = runner.chromium.launch(headless=True)
    context, page = open_as(browser, "contractor", 1440)
    failures = []
    page.on("pageerror", lambda error: failures.append(str(error)))
    status = page.get_by_label(re.compile(r"Status.*step 1"))
    for value in ("IN_PROGRESS", "ON_HOLD", "NOT_STARTED", "COMPLETED"):
        status.select_option(value)
        expect(status).to_have_value(value)
    page.get_by_label(re.compile(r"Status.*step 2")).select_option("IN_PROGRESS")
    status.focus(); page.keyboard.press("Tab")
    assert page.evaluate("document.activeElement.tagName !== 'BODY'")
    page.get_by_label(re.compile(r"Line note")).fill(private_note)
    assert page.get_by_role("tab",name="Checklist",exact=True).evaluate("el => getComputedStyle(el).backgroundColor") == "rgb(30, 64, 175)"
    first_check = page.get_by_role("checkbox", name="Mark Primer completed", exact=True)
    first_check.uncheck()
    expect(status).to_have_value("NOT_STARTED")
    first_check.check()
    expect(status).to_have_value("COMPLETED")
    page.get_by_role("button",name="Filter work steps: Completed",exact=True).click()
    expect(page.locator(".schedule-work-items select")).to_have_count(1)
    page.get_by_role("button",name="Filter work steps: Not started",exact=True).click()
    expect(page.get_by_text("No work steps match this filter.",exact=True)).to_be_visible()
    page.get_by_role("button",name="Filter work steps: All steps",exact=True).click()
    page.get_by_role("tab",name="Checklist",exact=True).focus()
    page.keyboard.press("ArrowRight")
    expect(page.get_by_role("tab",name="Status & notes",exact=True)).to_be_focused()
    expect(page.get_by_label(re.compile(r"Line note"))).to_have_value(private_note)
    page.keyboard.press("ArrowLeft")
    expect(page.get_by_role("tab",name="Checklist",exact=True)).to_be_focused()
    with page.expect_response(lambda response: response.request.method=="PATCH" and "/work-items/" in response.url) as saved:
        page.get_by_role("button", name="Save update", exact=True).click()
    assert saved.value.status == 200
    expect(page.get_by_text("Work update saved.", exact=True)).to_be_visible()
    page.get_by_label(re.compile(r"Line note")).fill("Retained draft")
    page.get_by_role("button", name="Hide details", exact=True).first.click()
    page.locator("article").filter(has=page.get_by_role("heading", name="STEPS-TEST", exact=True)).get_by_role("button", name="View details", exact=True).click()
    expect(page.get_by_label(re.compile(r"Line note"))).to_have_value("Retained draft")
    page.get_by_label(re.compile(r"Line note")).fill(private_note)
    for width in (1440,768,390,360):
        page.set_viewport_size({"width":width,"height":1000})
        assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth"), f"Overflow at {width}"
        page.set_viewport_size({"width":width,"height":3200})
        page.locator(".schedule-work-items").screenshot(path=str(screens / f"contractor-{width}.png"))
    page.get_by_role("tab",name="Status & notes",exact=True).click()
    for width in (1440,768,390,360):
        page.set_viewport_size({"width":width,"height":1000})
        assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth"), f"Notes overflow at {width}"
        page.set_viewport_size({"width":width,"height":3200})
        page.locator(".schedule-work-items").screenshot(path=str(screens / f"status-notes-{width}.png"))
    context.close()
    context, page = open_as(browser, "contractor", 390, "STEPS-START-QA", "Bedroom walls")
    expect(page.locator(".schedule-work-items select")).to_be_disabled()
    expect(page.get_by_text("Start work to update step statuses", exact=True)).to_be_visible()
    expect(page.locator(".schedule-work-items").get_by_role("button",name="Start work",exact=True)).to_be_visible()
    page.once("dialog", lambda dialog: dialog.accept())
    with page.expect_response(lambda response: response.request.method=="POST" and "/progress/" in response.url) as started:
        page.locator(".schedule-work-items").get_by_role("button",name="Start work",exact=True).click()
    assert started.value.status == 200
    expect(page.locator(".schedule-work-items select")).to_be_enabled()
    page.locator(".schedule-work-items select").select_option("IN_PROGRESS")
    with page.expect_response(lambda response: response.request.method=="PATCH" and "/work-items/" in response.url) as update:
        page.locator(".schedule-work-items").get_by_role("button",name="Save update",exact=True).click()
    assert update.value.status == 200
    context.close()
    context, page = open_as(browser, "customer", 390)
    expect(page.locator(".schedule-work-items select")).to_have_count(0)
    expect(page.locator(".schedule-work-items textarea")).to_have_count(0)
    assert "PRIVATE-BROWSER-NOTE" not in page.locator(".schedule-work-items").inner_text()
    expect(page.locator(".swi-status-tag").get_by_text("Completed", exact=True)).to_be_visible()
    assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
    page.set_viewport_size({"width":390,"height":3200})
    page.locator(".schedule-work-items").screenshot(path=str(screens / "customer-390.png"))
    page.get_by_role("tab",name="Status",exact=True).click()
    expect(page.locator(".schedule-work-items textarea")).to_have_count(0)
    assert "PRIVATE-BROWSER-NOTE" not in page.locator(".schedule-work-items").inner_text()
    assert not failures, failures
    context.close(); browser.close()
print("PASS: Stitch checklist/status views, keyboard tabs, checkbox/filter controls, all statuses, explicit start and API save, draft retention, customer privacy and layouts at 360/390/768/1440px.")
