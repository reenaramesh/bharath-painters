"""Local browser QA with mocked APIs; Django tests cover the real API separately."""
import json
from pathlib import Path
from urllib.parse import urlencode
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright, expect

BASE = 'http://127.0.0.1:5173'
OUT = Path(__file__).parent / 'share-contact'
OUT.mkdir(exist_ok=True)
USER = {'id': 99001, 'role': 'CONTRACTOR', 'first_name': 'QA'}

with sync_playwright() as p:
    browser = p.chromium.launch()
    context = browser.new_context()
    context.add_init_script("localStorage.setItem('bharath_user', JSON.stringify(%s)); localStorage.setItem('bharath_access','qa');" % json.dumps(USER))
    page = context.new_page()
    errors, writes = [], []
    state = {'existing': None, 'save_status': 500, 'category': None}
    page.on('pageerror', lambda error: errors.append(str(error)))

    def api(route):
        url = route.request.url
        if not urlsplit(url).path.startswith('/api/'):
            return route.continue_()
        if route.request.method == 'POST':
            writes.append(route.request.post_data_json)
            return route.fulfill(status=state['save_status'], json={'detail': 'Temporary save failure'} if state['save_status'] != 201 else {'id': 7788})
        if '/accounts/me/' in url:
            return route.fulfill(json=USER)
        if 'shared-contact-lookup' in url:
            return route.fulfill(json={'mobile': '+919876543212', 'existing_url': state['existing']})
        if '/painter-contacts/7788/' in url:
            return route.fulfill(json={'id': 7788, 'name': 'Edited Name', 'mobile': '+919876543212', 'remarks': 'Call tomorrow', 'verified': False})
        return route.fulfill(json=[])

    page.route('**/api/**', api)
    page.goto(BASE + '/share-contact#' + urlencode({'text': 'Ravi Kumar\n+91 98765 43212'}))
    page.wait_for_load_state('networkidle')
    expect(page.get_by_label('Name', exact=True)).to_have_value('Ravi Kumar')
    expect(page.get_by_label('Mobile Number')).to_have_value('+91 98765 43212')
    assert not writes
    assert page.get_by_role('radio').count() == 2
    page.get_by_role('button', name='Save Contact').click()
    assert not writes, 'category required'
    page.get_by_label('Painter', exact=True).check()
    page.get_by_label('Name', exact=True).fill('Edited Name')
    page.get_by_label('Remarks').fill('Call tomorrow')
    page.get_by_label('Name', exact=True).focus()
    page.keyboard.press('Tab')
    expect(page.get_by_label('Mobile Number')).to_be_focused()
    assert page.get_by_label('Mobile Number').evaluate("e => getComputedStyle(e).outlineStyle !== 'none'")
    expect(page.get_by_role('button', name='Save Contact')).to_be_enabled()
    page.get_by_role('button', name='Save Contact').click()
    expect(page.get_by_role('alert')).to_contain_text('Temporary save failure')
    page.reload()
    expect(page.get_by_label('Name', exact=True)).to_have_value('Edited Name')
    expect(page.get_by_label('Painter', exact=True)).to_be_checked()
    expect(page.get_by_label('Remarks')).to_have_value('Call tomorrow')
    page.goto(BASE + '/share-contact#share_error=1')
    expect(page.get_by_role('alert')).to_contain_text('could not be read')
    expect(page.get_by_label('Name', exact=True)).to_have_value('Edited Name')
    expect(page.get_by_label('Remarks')).to_have_value('Call tomorrow')
    # Clear the import error by starting another valid share, then restore edits.
    page.goto(BASE + '/share-contact#' + urlencode({'title': 'Edited Name', 'text': '+91 98765 43212'}))
    page.get_by_label('Painter', exact=True).check()
    page.get_by_label('Remarks').fill('Call tomorrow')
    for width in (360, 390, 430, 768, 1440):
        expect(page.get_by_role('button', name='Save Contact')).to_be_enabled()
        page.set_viewport_size({'width': width, 'height': 900})
        assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth'), width
        page.screenshot(path=str(OUT / f'review-{width}.png'), full_page=True)
    # Existing contacts replace the save control and category switches recheck.
    state['existing'] = '/customers/7788'
    page.get_by_label('Customer', exact=True).check()
    expect(page.get_by_role('link', name='View Existing Contact')).to_have_attribute('href', '/customers/7788')
    assert page.get_by_role('button', name='Save Contact').count() == 0
    state['existing'] = None
    page.get_by_label('Painter', exact=True).check()
    expect(page.get_by_role('button', name='Save Contact')).to_be_enabled()
    context.set_offline(True)
    # Route mocks are still active offline; explicitly fail the write.
    page.route('**/api/accounts/painter-contacts/', lambda route: route.abort())
    page.get_by_role('button', name='Save Contact').click()
    expect(page.get_by_role('alert')).to_contain_text('Contact was not saved')
    expect(page.get_by_label('Remarks')).to_have_value('Call tomorrow')
    context.set_offline(False)
    page.unroute('**/api/accounts/painter-contacts/')
    state['save_status'] = 201
    page.get_by_role('button', name='Save Contact').click()
    page.wait_for_url('**/painters/contacts/7788')
    expect(page.get_by_text('Painter contact · Unverified')).to_be_visible()
    # Real service worker, real multipart navigation POST, no backend mock.
    page.evaluate("async () => { await navigator.serviceWorker.register('/sw.js'); await navigator.serviceWorker.ready; }")
    page.reload()
    page.wait_for_function('navigator.serviceWorker.controller !== null')
    page.evaluate("""() => { const form = document.createElement('form'); form.method='POST'; form.action='/share-target'; form.enctype='multipart/form-data';
      for (const [name,value] of Object.entries({title:'Shared via POST',text:'+919876543212'})) { const input=document.createElement('input'); input.name=name; input.value=value; form.append(input); }
      document.body.append(form); form.submit(); }""")
    page.wait_for_url('**/share-contact*')
    expect(page.get_by_label('Name', exact=True)).to_have_value('Shared via POST')
    expect(page.get_by_label('Mobile Number')).to_have_value('+919876543212')
    assert not errors, errors
    # Guest shares retain data and present a sign-in path; other roles cannot save.
    for user in (None, {'id': 99002, 'role': 'CUSTOMER'}):
        guest = browser.new_context()
        if user:
            guest.add_init_script("localStorage.setItem('bharath_user', JSON.stringify(%s))" % json.dumps(user))
        tab = guest.new_page()
        tab.goto(BASE + '/share-contact#' + urlencode({'text': '9876543212'}))
        if user:
            expect(tab.get_by_role('alert')).to_contain_text('Only contractors')
        else:
            expect(tab.get_by_role('link', name='Sign in')).to_be_visible()
        assert tab.get_by_role('button', name='Save Contact').count() == 0
        guest.close()
    print('PASS: prefill, explicit save, required category, duplicate link, failure/reload retention, offline failure, painter navigation, guest/role denial, multipart POST and 360/390/430/768/1440px overflow/screenshots')
    browser.close()
