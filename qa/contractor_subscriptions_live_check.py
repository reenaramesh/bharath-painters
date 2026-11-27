"""Read-only check of the local contractor subscription page and billing API."""
import json
import os
import sys
from pathlib import Path

root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'backend'))
os.environ.setdefault('DJANGO_SETTINGS_MODULE','config.settings')
import django
django.setup()
from quotations.models import PropertyMeasurement
from rest_framework_simplejwt.tokens import AccessToken
from playwright.sync_api import sync_playwright, expect

record=PropertyMeasurement.objects.select_related('contractor').get(reference_no='BPM-2026-00086')
user=record.contractor
token=str(AccessToken.for_user(user))
out=root/'qa'/'contractor-subscriptions'
out.mkdir(exist_ok=True)
with sync_playwright() as p:
    browser=p.chromium.launch()
    context=browser.new_context(viewport={'width':1440,'height':1000})
    context.add_init_script('localStorage.setItem("bharath_user",'+json.dumps(json.dumps({'id':user.id,'role':user.role,'is_verified':True,'verification_status':'VERIFIED','preferred_language':'en'}))+');localStorage.setItem("bharath_access",'+json.dumps(token)+');')
    page=context.new_page()
    errors=[]
    page.on('pageerror',lambda error:errors.append(str(error)))
    page.set_default_timeout(20000)
    with page.expect_response(lambda response: response.url.endswith('/api/billing/contractor-packages/')) as loaded:
        page.goto('http://127.0.0.1:5173/my-packages')
    response=loaded.value
    assert response.ok, response.status
    plans=response.json()['plans']
    assert plans, 'No active contractor plans are configured.'
    for width in [390,1024,1440]:
        page.set_viewport_size({'width':width,'height':1000})
        for plan in plans:
            expect(page.get_by_role('heading',name=plan['name'],exact=True).last).to_be_visible()
        if width >= 1024:
            expect(page.locator('.bp-topbar-right').get_by_role('button',name='Home',exact=True)).to_be_visible()
            expect(page.locator('.bp-topbar-right .bp-topbar-page-reference')).to_be_visible()
            expect(page.locator('.bp-topbar-right').get_by_role('button',name='Profile menu',exact=True)).to_be_visible()
            boxes=page.locator('.bp-topbar').evaluate('e=>({search:e.querySelector(".bp-topbar-search").getBoundingClientRect().toJSON(),right:e.querySelector(".bp-topbar-right").getBoundingClientRect().toJSON()})')
            assert boxes['search']['x']+boxes['search']['width'] <= boxes['right']['x']+1, (width,boxes)
        else:
            expect(page.locator('.bp-topbar-desktop-identity')).to_have_count(0)
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
        page.screenshot(path=str(out/f'{width}-live-plans.png'),full_page=True)
        print(f'{width}px: {len(plans)} configured contractor plans rendered from the live API',flush=True)
    assert not errors,errors
    browser.close()
