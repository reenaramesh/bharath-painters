"""Actual application shell with isolated HTTP fixtures; no external writes."""
import json
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright, expect

OUT = Path(__file__).parent / 'application-ui-migration' / 'shell'
OUT.mkdir(parents=True, exist_ok=True)
USER = {'id': 99102, 'role': 'CONTRACTOR', 'first_name': 'Ravi', 'mobile': '+919876543210', 'is_verified': True, 'verification_status': 'VERIFIED', 'preferred_language': 'en'}
CUSTOMER = {'id': 711, 'name': 'Ravi QA Customer', 'mobile': '+919876543211', 'status': 'NEW', 'connection_status': 'CONNECTED', 'account_status': 'ACTIVE', 'properties': [], 'quotations': [], 'follow_ups': [], 'work_history': []}

with sync_playwright() as p:
    browser = p.chromium.launch()
    context = browser.new_context(viewport={'width': 1440, 'height': 1000})
    context.add_init_script("localStorage.setItem('bharath_user',JSON.stringify(%s));localStorage.setItem('bharath_access','qa');" % json.dumps(USER))
    page = context.new_page()
    page.set_default_timeout(12000)
    errors, writes = [], []
    state = {'read': False}
    page.on('pageerror', lambda error: (errors.append(str(error)), print('Browser error:', str(error), flush=True)))

    def api(route):
        path = urlsplit(route.request.url).path
        if not path.startswith('/api/'):
            return route.continue_()
        if route.request.method != 'GET':
            payload = route.request.post_data_json
            writes.append((path, payload))
            if path == '/api/accounts/me/': USER.update(payload)
            elif path == '/api/quotations/notifications/': state['read'] = True
            else: raise AssertionError(('Unexpected fixture mutation', path))
            return route.fulfill(json=USER if path.endswith('/me/') else {})
        data = []
        if path == '/api/accounts/me/': data = USER
        elif path == '/api/accounts/menu-visibility/': data = {}
        elif path == '/api/accounts/contractor-profile/': data = {**USER, 'company_name': 'Ravi Services'}
        elif path == '/api/quotations/global-search/': data = [{'type': 'customer', 'title': CUSTOMER['name'], 'subtitle': 'Bengaluru', 'link': '/customers/711'}]
        elif path == '/api/quotations/notifications/': data = {'results': [{'id': 21, 'message': 'Site visit updated', 'title': 'Site visit updated', 'link': '/site-visits', 'is_read': state['read']}], 'unread_count': 0 if state['read'] else 1}
        elif path == '/api/quotations/customers/': data = [CUSTOMER]
        elif path == '/api/quotations/customers/711/': data = CUSTOMER
        elif path.endswith('/events/'): data = {'results': []}
        return route.fulfill(json=data)

    page.route('**/api/**', api)
    page.goto('http://127.0.0.1:5173/customers')
    try:
        expect(page.locator('main h1').first).to_be_visible(timeout=20000)
    except Exception:
        print('Initial page:', page.url, page.locator('body').inner_text()[:2000], flush=True)
        page.screenshot(path=str(OUT / 'initial-failure.png'), full_page=True)
        raise
    menu_search = page.get_by_role('searchbox', name='Search menu', exact=True)
    menu_search.fill('Painters')
    expect(page.locator('.ws-nav-link[href="/painter-contacts"]')).to_be_visible()
    expect(page.locator('.ws-nav-link[href="/customers"]')).to_have_count(0)
    menu_search.fill('')
    search = page.get_by_role('searchbox', name='Search customers, quotations, and properties')
    search.fill('Ravi')
    page.locator('.bp-topbar-search').get_by_role('button').filter(has_text=CUSTOMER['name']).click()
    page.wait_for_url('**/customers/711')
    expect(page.locator('main h1')).to_contain_text(CUSTOMER['name'])
    expect(search).to_have_value('')
    page.get_by_role('button', name='Notifications', exact=True).click()
    panel = page.locator('#topbar-notifications-panel')
    expect(panel).to_be_visible()
    panel.get_by_role('button').filter(has_text='Site visit updated').click()
    page.wait_for_url('**/site-visits')
    assert state['read']
    assert ('/api/quotations/notifications/', {'id': 21}) in writes
    profile = page.get_by_role('button', name='Profile menu', exact=True)
    profile.click()
    expect(page.locator('#topbar-profile-menu')).to_be_visible()
    page.keyboard.press('Escape')
    expect(page.locator('#topbar-profile-menu')).to_have_count(0)
    expect(profile).to_be_focused()
    language = page.locator('.bp-topbar select')
    language.select_option('kn')
    page.wait_for_function('document.documentElement.lang==="kn"')
    expect(language).to_have_value('kn')
    page.screenshot(path=str(OUT / 'kannada-shell-1440.png'), full_page=True)
    language.select_option('en')
    page.wait_for_function('document.documentElement.lang==="en"')
    page.set_viewport_size({'width': 320, 'height': 844})
    opener = page.get_by_role('button', name='Open navigation', exact=True)
    opener.click()
    expect(page.get_by_role('dialog', name='Workspace navigation')).to_be_visible()
    page.screenshot(path=str(OUT / 'mobile-menu-320.png'), full_page=True)
    page.keyboard.press('Escape')
    expect(opener).to_be_focused()
    assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
    assert not errors, errors
    browser.close()
print('PASS shell: menu search, API-backed global search, notification read/navigation, profile Escape/focus, persisted language selection and 320px drawer')
