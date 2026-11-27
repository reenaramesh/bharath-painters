"""Actual contractor screens, isolated HTTP fixtures, no business-data writes."""
import json
import re
import sys
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright, expect

BASE = 'http://127.0.0.1:5173'
BASELINE = '--baseline' in sys.argv
OUT = Path(__file__).parent / 'contractor-people-ui' / ('before' if BASELINE else 'after')
OUT.mkdir(parents=True, exist_ok=True)
USER = {'id': 99001, 'role': 'CONTRACTOR', 'first_name': 'Ravi', 'is_verified': True, 'verification_status': 'VERIFIED', 'preferred_language': 'en'}
CUSTOMER = {'id': 711, 'name': 'Srinivasa Rao & Family', 'mobile': '+919876543212', 'bharath_id': 'BP-C-711', 'status': 'NEW', 'connection_status': 'CONNECTED', 'city': 'Bengaluru', 'email': 'sample@example.invalid', 'properties': [], 'quotations': [], 'follow_ups': [], 'work_history': [], 'requirement': 'Interior repainting for the family home.', 'account_status': 'ACTIVE'}
SAVED = {**CUSTOMER, 'id': 712, 'name': 'A customer with a long family name for a compact screen', 'mobile': '+919876543213', 'is_saved_contact': True, 'connection_status': 'NOT_CONNECTED'}
PAINTER = {'id': 713, 'name': 'Rajesh Kumar', 'mobile': '+919876543214', 'remarks': 'Interior painter. Call after 6 pm.', 'verified': False}

with sync_playwright() as p:
    browser = p.chromium.launch()
    context = browser.new_context()
    context.add_init_script("localStorage.setItem('bharath_user', JSON.stringify(%s));localStorage.setItem('bharath_access','qa');" % json.dumps(USER))
    page = context.new_page()
    page.set_default_timeout(12000)
    errors, writes = [], []
    state = {'save_fails': True, 'empty': False}
    page.on('pageerror', lambda e: errors.append(str(e)))

    def api(route):
        path = urlsplit(route.request.url).path
        if not path.startswith('/api/'):
            return route.continue_()
        if route.request.method != 'GET':
            writes.append((path, route.request.post_data_json))
            if path.endswith('/check-mobile/'):
                return route.fulfill(json={'state': 'NEW', 'customer_exists': False})
            return route.fulfill(status=400 if state['save_fails'] else 201, json={'mobile': ['Please enter a valid mobile number.']} if state['save_fails'] else CUSTOMER)
        data = []
        if path == '/api/accounts/me/': data = USER
        elif path == '/api/accounts/menu-visibility/': data = {}
        elif path == '/api/accounts/contractor-profile/': data = {**USER, 'company_name': 'Bharath Painters', 'app_primary_color': '#245b75', 'app_accent_color': '#508398'}
        elif path == '/api/quotations/customers/': data = [] if state['empty'] else [CUSTOMER, SAVED]
        elif path == '/api/quotations/customers/711/': data = CUSTOMER
        elif path == '/api/quotations/customers/712/': data = SAVED
        elif path == '/api/accounts/painter-contacts/': data = [PAINTER]
        elif path == '/api/accounts/painter-contacts/713/': data = PAINTER
        elif path == '/api/quotations/contractor-connections/': data = [{'id': 1, 'recipient': 55, 'requester': USER['id'], 'viewer_authority': 'REQUESTER', 'status': 'CONNECTED', 'recipient_company': 'Sri Sai Painting Services', 'recipient_name': 'Suresh', 'completed_work_orders': 3}]
        elif path == '/api/accounts/contractors/': data = [{'id': 55, 'company_name': 'Sri Sai Painting Services', 'owner_name': 'Suresh', 'mobile': '+919876543215'}]
        elif path.endswith('/events/'): data = {'results': []}
        return route.fulfill(json=data)

    page.route('**/api/**', api)
    screens = [('customers', '/customers'), ('customer-detail', '/customers/711'), ('saved-customer', '/customers/712'), ('painters', '/painter-contacts'), ('painter-detail', '/painters/contacts/713'), ('contractors', '/contractor-network')]
    for width in (() if '--behavior-only' in sys.argv else (360, 390, 430, 768, 1440)):
        page.set_viewport_size({'width': width, 'height': 950})
        for name, path in screens:
            page.goto(BASE + path)
            expect(page.locator('main h1').first).to_be_visible()
            page.wait_for_load_state('networkidle')
            assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'), (width, name)
            if not BASELINE:
                clipped = page.locator('.people-header-action:visible').evaluate_all('elements => elements.filter(e => e.scrollWidth > e.clientWidth + 1).map(e => e.textContent)')
                assert not clipped, (width, name, 'clipped header actions', clipped)
            page.screenshot(path=str(OUT / f'{name}-{width}.png'), full_page=True)
    page.set_viewport_size({'width': 390, 'height': 950})
    page.goto(BASE + '/customers')
    page.get_by_role('button', name='Add customer', exact=True).click()
    dialog = page.get_by_role('dialog')
    expect(dialog).to_be_visible()
    for width in (360, 390, 430, 768, 1440):
        page.set_viewport_size({'width': width, 'height': 950})
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        if not BASELINE:
            assert dialog.bounding_box()['height'] < 650, 'Small add form should fit its content'
        page.screenshot(path=str(OUT / f'add-customer-{width}.png'), full_page=True)
    page.set_viewport_size({'width': 390, 'height': 950})
    if BASELINE:
        assert not writes
        print('PASS baseline: six actual screens at five widths and customer form captured')
        browser.close()
        sys.exit(0)
    # New modal behavior must work with keyboard, not just pointer controls.
    assert dialog.evaluate('e => e.tagName') == 'DIALOG'
    assert page.evaluate("document.body.style.overflow === 'hidden'"), 'A modal must lock background scrolling'
    page.keyboard.press('Escape')
    expect(page.get_by_role('dialog')).to_have_count(0)
    expect(page.get_by_role('button', name='Add customer', exact=True)).to_be_focused()
    page.get_by_role('button', name='Add customer', exact=True).click()
    page.get_by_label('Mobile number', exact=True).fill('123')
    page.get_by_label('Customer name', exact=True).fill('Test Customer')
    page.get_by_role('button', name='Save customer', exact=True).click()
    expect(page.get_by_role('dialog').get_by_role('alert')).to_contain_text('valid mobile number')
    expect(page.get_by_label('Customer name', exact=True)).to_have_value('Test Customer')
    assert writes[-1] == ('/api/quotations/customers/', {'name': 'Test Customer', 'mobile': '123'})
    page.once('dialog', lambda prompt: prompt.dismiss())
    page.keyboard.press('Escape')
    expect(page.get_by_role('dialog')).to_be_visible()
    expect(page.get_by_label('Customer name', exact=True)).to_have_value('Test Customer')
    page.once('dialog', lambda prompt: prompt.accept())
    page.keyboard.press('Escape')
    expect(page.get_by_role('dialog')).to_have_count(0)
    page.get_by_role('button', name='Bulk upload customers').click()
    expect(page.get_by_role('dialog', name='Bulk import customers')).to_be_visible()
    page.keyboard.press('Escape')
    expect(page.get_by_role('dialog')).to_have_count(0)
    page.get_by_role('textbox', name='Search by customer ID, name, mobile, city or email').fill('not found')
    expect(page.get_by_text('No customers found').first).to_be_visible()
    page.goto(BASE + '/customers/712')
    page.get_by_role('button', name='Edit saved details').click()
    expect(page.get_by_role('dialog', name='Edit customer')).to_be_visible()
    page.keyboard.press('Escape')
    expect(page.get_by_role('dialog')).to_have_count(0)
    page.goto(BASE + '/contractor-network')
    page.get_by_role('button', name='Find contractor', exact=True).click()
    expect(page.get_by_role('dialog', name='Find contractor')).to_be_visible()
    page.screenshot(path=str(OUT / 'find-contractor-390.png'), full_page=True)
    page.keyboard.press('Escape')
    expect(page.get_by_role('dialog')).to_have_count(0)
    page.get_by_role('button', name=re.compile('View profile of')).first.click()
    expect(page.get_by_role('dialog', name='Contractor profile', exact=True)).to_be_visible()
    page.screenshot(path=str(OUT / 'contractor-profile-390.png'), full_page=True)
    page.keyboard.press('Escape')
    expect(page.get_by_role('dialog')).to_have_count(0)
    if '--axe' in sys.argv:
        for path in ('/customers', '/painter-contacts', '/contractor-network'):
            page.goto(BASE + path)
            expect(page.locator('main h1').first).to_be_visible()
            page.wait_for_load_state('networkidle')
            page.add_script_tag(url='https://cdnjs.cloudflare.com/ajax/libs/axe-core/4.10.3/axe.min.js')
            violations = page.evaluate("async () => (await axe.run(document.querySelector('main'), {runOnly: {type: 'tag', values: ['wcag2a','wcag2aa','wcag21aa']}})).violations.map(v => ({id:v.id, impact:v.impact, nodes:v.nodes.map(n=>n.target)}))")
            print('Accessibility', path, json.dumps(violations), flush=True)
            assert not violations, (path, violations)
    assert not errors, errors
    print('PASS pilot: six screens/five widths, native modal Escape/focus restoration, failed-save retention and unchanged payload, import/edit Escape, search and no runtime errors')
    browser.close()
