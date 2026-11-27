"""Exercise localhost with isolated records; existing customer data is untouched."""
import os
import sys
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
import django
django.setup()
from accounts.models import BharathUser, ContractorProfile
from quotations.models import Customer, ContractorCustomerConnection, Property, PropertyMeasurement, PropertyRoom, MeasurementSurface, MeasurementOpening, Quotation, ServiceCategory, PaintType, Unit
from rest_framework_simplejwt.tokens import AccessToken
from playwright.sync_api import sync_playwright, expect

out = ROOT / "qa" / "combined-measurements"
out.mkdir(exist_ok=True)
user = customer = site = None
try:
    user = BharathUser.objects.create_user(mobile="9" + str(int(uuid.uuid4().hex[:10], 16))[-9:].zfill(9), role="CONTRACTOR", first_name="Combined Measurement QA", is_verified=True, verification_status="VERIFIED")
    ContractorProfile.objects.get_or_create(user=user, defaults={"company_name": "Measurement QA"})
    customer = Customer.objects.create(contractor=user, name="Measurement QA Customer", mobile="9888880813")
    connection = ContractorCustomerConnection.objects.create(contractor=user, customer=customer, status="CONNECTED")
    site = Property.objects.create(contractor=user, customer=customer, connection=connection, name="Interior and exterior QA home", measurement_type="EXTERIOR")
    records = [PropertyMeasurement.objects.create(property=site, contractor=user, status="IN_PROGRESS") for _ in range(2)]
    for record, area, name in zip(records, ["INTERIOR", "EXTERIOR"], ["Bedroom", "Exterior walls"]):
        room = PropertyRoom.objects.create(property=site, measurement_record=record, painting_area=area, name=name)
        surface = MeasurementSurface.objects.create(property=site, measurement_record=record, room=room, work_area=area, surface_type="WALL", name=name + " wall", length=10, breadth=10)
        if area == "INTERIOR":
            MeasurementOpening.objects.create(surface=surface, opening_type="WINDOW", width=2, height=5)
    category = ServiceCategory.objects.create(created_by=user, name="Painting")
    PaintType.objects.create(created_by=user, service_category=category, name="QA Emulsion")
    Unit.objects.create(created_by=user, name="Sq ft")
    token = str(AccessToken.for_user(user))
    with sync_playwright() as p:
        browser = p.chromium.launch()
        context = browser.new_context(viewport={"width": 1440, "height": 1000})
        context.add_init_script("localStorage.setItem('bharath_user', " + repr(__import__('json').dumps({"id": user.id, "role": "CONTRACTOR", "is_verified": True, "verification_status": "VERIFIED", "preferred_language": "en", "first_name": "QA"})) + ");localStorage.setItem('bharath_access', " + repr(token) + ");")
        page = context.new_page()
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.on("dialog", lambda dialog: dialog.accept())
        page.set_default_timeout(20000)
        def saved_records():
            response = page.request.get(f"http://127.0.0.1:5173/api/quotations/properties/{site.id}/measurement-records/", headers={"Authorization": f"Bearer {token}"})
            assert response.ok
            return response.json()
        url = f"http://127.0.0.1:5173/properties/{site.id}"
        page.goto(url)
        expect(page.get_by_role("button", name="Continue measurement", exact=True)).to_be_visible()
        for width in [360, 390, 430, 768, 1440]:
            page.set_viewport_size({"width": width, "height": 1000})
            checkbox = page.get_by_role("checkbox", name=f"Combine {records[0].reference_no}").filter(visible=True)
            expect(checkbox).to_be_visible()
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), f"Overflow at {width}px"
            if width < 640:
                assert page.locator(".bp-measurement-records > header").bounding_box()["height"] < 260
            page.screenshot(path=str(out / f"{width}-separate.png"), full_page=True)
        for record in records:
            page.get_by_role("checkbox", name=f"Combine {record.reference_no}").filter(visible=True).check()
        page.get_by_role("button", name="Combine measurements (2)", exact=True).click()
        expect(page.get_by_role("checkbox", name=f"Combine {records[1].reference_no}")).to_have_count(0)
        assert len(saved_records()) == 1
        assert saved_records()[0]["total_sqft"] == "190.00"
        expect(page.get_by_text("Interior: 90 sq ft", exact=True).filter(visible=True)).to_be_visible()
        expect(page.get_by_text("Exterior: 100 sq ft", exact=True).filter(visible=True)).to_be_visible()
        for width in [390, 1440]:
            page.set_viewport_size({"width": width, "height": 1000})
            page.screenshot(path=str(out / f"{width}-combined.png"), full_page=True)
        page.get_by_role("button", name="Continue measurement", exact=True).click()
        page.wait_for_url(f"**/properties/{site.id}/measurements?measurement={records[0].id}")
        expect(page.get_by_role("heading", name="Measurements", exact=True)).to_be_visible()
        assert len(saved_records()) == 1
        print("Responsive property UI, combine via localhost API, totals and continued reference passed.", flush=True)
        page.goto(f"http://127.0.0.1:5173/quotations/new?customer={customer.id}&property={site.id}&measurement={records[0].id}")
        expect(page.get_by_label("Area Calculation *", exact=True)).to_have_value(str(records[0].id))
        page.get_by_role("button", name="Add / edit measured areas", exact=True).click()
        page.wait_for_url(f"**/properties/{site.id}/measurements?measurement={records[0].id}")
        page.go_back()
        page.get_by_role("button", name="Continue", exact=True).click()
        expect(page.get_by_role("button", name="Add Painting Item", exact=True)).to_be_visible()
        for area, total in [("Interior", "90"), ("Exterior", "100")]:
            page.get_by_role("button", name="Add Painting Item", exact=True).click()
            dialog = page.get_by_role("dialog")
            dialog.get_by_role("radio", name=area, exact=True).check()
            dialog.get_by_role("checkbox", name="Select surface Walls", exact=True).check()
            dialog.get_by_role("button", name="Select all", exact=True).click()
            expect(dialog.get_by_role("textbox", name="Total Area", exact=True)).to_have_value(total)
            dialog.get_by_role("combobox", name="Product", exact=True).select_option(label="QA Emulsion")
            dialog.get_by_role("spinbutton", name="Rate", exact=True).fill("20")
            dialog.get_by_role("button", name="Add to Quotation", exact=True).click()
            expect(dialog).to_have_count(0)
        for width in [390, 1440]:
            page.set_viewport_size({"width": width, "height": 1000})
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            page.screenshot(path=str(out / f"{width}-both-quotation.png"), full_page=True)
        assert len(saved_records()) == 1
        page.get_by_role("button", name="Continue", exact=True).click()
        with page.expect_response(lambda response: response.request.method == "POST" and response.url.rstrip("/").endswith("/api/quotations/create")) as saved:
            page.get_by_role("button", name="Save draft", exact=True).click()
        assert saved.value.ok, saved.value.text()
        quote = saved.value.json()
        assert quote["measurement_record"] == records[0].id
        assert sorted(float(item["quantity"]) for item in quote["items"]) == [90, 100]
        assert not errors, errors
        browser.close()
        print("One measurement -> quotation -> interior and exterior painting items with separate quantities passed.", flush=True)
finally:
    if site:
        Quotation.objects.filter(property=site).delete()
        site.delete()
    if customer:
        customer.delete()
    if user:
        PaintType.objects.filter(created_by=user).delete()
        ServiceCategory.objects.filter(created_by=user).delete()
        Unit.objects.filter(created_by=user).delete()
        user.delete()
    print("Isolated QA records removed.", flush=True)
