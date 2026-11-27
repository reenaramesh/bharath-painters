"""Painter module browser behavior with mocked APIs; Django tests cover ownership."""
import json
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright, expect

BASE = 'http://127.0.0.1:5173'
OUT = Path(__file__).parent / 'painter-module'
OUT.mkdir(exist_ok=True)
USER = {'id': 99001, 'role': 'CONTRACTOR', 'first_name': 'QA', 'is_verified': True, 'verification_status': 'VERIFIED'}
CONTACTS = [
    {'id': 711, 'name': 'Ravi Kumar', 'mobile': '+919876543212', 'remarks': 'Call tomorrow', 'verified': False},
    {'id': 712, 'name': 'A painter with a long name that must wrap on a narrow mobile screen', 'mobile': '+4791234567', 'remarks': 'Interior painting\nBring colour samples', 'verified': False},
]

with sync_playwright() as p:
    browser = p.chromium.launch()
    context = browser.new_context()
    context.add_init_script("localStorage.setItem('bharath_user', JSON.stringify(%s));localStorage.setItem('bharath_access','qa');" % json.dumps(USER))
    page = context.new_page()
    errors, posts = [], []
    state = {'fail_list': False, 'save': 'fail'}
    page.on('pageerror', lambda error: errors.append(str(error)))

    def api(route):
        path = urlsplit(route.request.url).path
        if not path.startswith('/api/'):
            return route.continue_()
        if path == '/api/accounts/me/':
            return route.fulfill(json=USER)
        if path == '/api/accounts/painter-contacts/':
            if route.request.method == 'POST':
                posts.append(route.request.post_data_json)
                if state['save'] == 'fail':
                    return route.fulfill(status=400, json={'mobile': ['Enter a valid mobile number.']})
                if state['save'] == 'duplicate':
                    return route.fulfill(json={'already_saved': True, 'existing_url': '/painters/contacts/711'})
                return route.fulfill(status=201, json=CONTACTS[0])
            return route.fulfill(status=500 if state['fail_list'] else 200, json={} if state['fail_list'] else CONTACTS)
        if path == '/api/accounts/painter-contacts/711/':
            return route.fulfill(json=CONTACTS[0])
        if path == '/api/accounts/painter-contacts/999/':
            return route.fulfill(status=404, json={'detail': 'Not found.'})
        if path == '/api/quotations/contractor-connections/':
            return route.fulfill(json=[{'id': 1, 'recipient': 55, 'requester': USER['id'], 'viewer_authority': 'REQUESTER', 'status': 'CONNECTED', 'recipient_company': 'Reference Contractor', 'recipient_name': 'Ravi', 'completed_work_orders': 0, 'active_work_orders': 0}])
        if path == '/api/accounts/contractors/':
            return route.fulfill(json=[{'id': 55, 'company_name': 'Reference Contractor', 'owner_name': 'Ravi', 'mobile': '+919876543212'}])
        return route.fulfill(json=[])

    page.route('**/api/**', api)
    page.goto(BASE + '/painter-contacts')
    module = page.locator('.painter-contacts-page')
    expect(module.get_by_role('heading', name='Painters', exact=True)).to_be_visible()
    expect(module.get_by_role('link', name='Ravi Kumar')).to_be_visible()
    expect(module.get_by_role('table', name='Painter contact list')).to_be_visible()
    expect(module.get_by_role('link', name='Call +4791234567', exact=True)).to_have_attribute('href', 'tel:+4791234567')
    expect(module.get_by_role('link', name='WhatsApp +4791234567', exact=True)).to_have_attribute('href', 'https://wa.me/4791234567')
    assert not posts
    for width in (360, 390, 430, 768, 1440):
        page.set_viewport_size({'width': width, 'height': 950})
        expect(module.get_by_role('columnheader', name='Actions')).to_have_count(0 if width < 768 else 1)
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'), width
        page.screenshot(path=str(OUT / f'list-{width}.png'), full_page=True)
    module.get_by_label('Search painters').fill('colour samples')
    expect(module.get_by_text('Ravi Kumar', exact=True)).to_have_count(0)
    module.get_by_label('Search painters').fill('not-found')
    expect(module.get_by_text('No matching painters')).to_be_visible()
    module.get_by_label('Search painters').fill('')
    module.get_by_role('button', name='Add Painter', exact=True).click()
    module.get_by_label('Name', exact=True).fill('New Painter')
    module.get_by_label('Mobile Number').fill('123')
    module.get_by_label('Remarks').fill('Private note')
    module.get_by_role('button', name='Save Painter', exact=True).click()
    expect(module.get_by_role('alert')).to_contain_text('Enter a valid mobile number')
    expect(module.get_by_label('Remarks')).to_have_value('Private note')
    for width in (360, 390, 430):
        page.set_viewport_size({'width': width, 'height': 950})
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'), width
        page.screenshot(path=str(OUT / f'form-error-{width}.png'), full_page=True)
    state['save'] = 'duplicate'
    module.get_by_label('Mobile Number').fill('9876543212')
    module.get_by_role('button', name='Save Painter', exact=True).click()
    expect(module.get_by_role('link', name='View Existing Contact')).to_have_attribute('href', '/painters/contacts/711')
    module.get_by_role('link', name='View Existing Contact').click()
    expect(page.get_by_role('link', name='Back to Painters')).to_have_attribute('href', '/painter-contacts')
    page.get_by_role('link', name='Back to Painters').click()
    module.get_by_role('button', name='Add Painter', exact=True).click()
    module.get_by_label('Name', exact=True).fill('Ravi Kumar')
    module.get_by_label('Mobile Number').fill('9876543212')
    state['save'] = 'success'
    module.get_by_role('button', name='Save Painter', exact=True).click()
    page.wait_for_url('**/painters/contacts/711')
    for width in (360, 390, 430, 1440):
        page.set_viewport_size({'width': width, 'height': 950})
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'), width
        page.screenshot(path=str(OUT / f'detail-{width}.png'), full_page=True)
    page.evaluate("history.pushState({}, '', '/painters/contacts/999'); dispatchEvent(new PopStateEvent('popstate'))")
    expect(page.get_by_role('alert')).to_contain_text('unavailable')
    page.go_back()
    expect(page.get_by_text('Painter contact · Unverified')).to_be_visible()
    state['fail_list'] = True
    page.get_by_role('link', name='Back to Painters').click()
    expect(module.get_by_role('alert')).to_contain_text('could not be loaded')
    state['fail_list'] = False
    module.get_by_role('button', name='Try again').click()
    expect(module.get_by_role('link', name='Ravi Kumar')).to_be_visible()
    page.goto(BASE + '/contractor-network')
    expect(page.get_by_role('table', name='Contractor network list')).to_be_visible()
    for width in (390, 1440):
        page.set_viewport_size({'width': width, 'height': 950})
        page.screenshot(path=str(OUT / f'contractor-reference-{width}.png'), full_page=True)
    assert not errors, errors
    print('PASS: independent module, list/search, manual add, validation retention, duplicates, save/detail/back navigation, list retry and 360/390/430/768/1440px screenshots/overflow')
    browser.close()
