"""Real browser -> authenticated API -> database -> admin report check.

Requires analytics_browser_server.py on 18007 and Vite on 5178.
No request interception or invented analytics metrics.
"""
import json
from pathlib import Path
import re
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / 'qa' / 'application-analytics'
OUTPUT.mkdir(exist_ok=True)
BASE = 'http://127.0.0.1:5178'


def login(page, mobile):
    page.goto(BASE + '/login')
    page.locator('input[autocomplete="username"]').fill(mobile)
    page.locator('input[autocomplete="current-password"]').fill('Analytics-QA-Only-2026')
    page.get_by_role('button', name=re.compile(r'^Sign in', re.I)).click()
    page.wait_for_url('**/dashboard')
    page.locator('main').wait_for()


with sync_playwright() as playwright:
    browser = playwright.chromium.launch()
    admin_context = browser.new_context(viewport={'width': 1440, 'height': 1000})
    admin = admin_context.new_page()
    errors = []
    admin.on('pageerror', lambda error: errors.append(str(error)))
    login(admin, '9000000202')
    admin.get_by_role('link', name='Application Analytics', exact=True).first.click()
    admin.get_by_text('No activity recorded for these filters', exact=True).wait_for()
    admin.screenshot(path=str(OUTPUT / 'empty-desktop.png'))
    context = browser.new_context(viewport={'width': 1440, 'height': 900})
    page = context.new_page()
    batches = []
    page.on('pageerror', lambda error: errors.append(str(error)))
    page.on('response', lambda response: batches.append({'status': response.status, 'body': response.request.post_data_json}) if '/application-analytics/events/' in response.url else None)
    login(page, '9000000201')
    page.get_by_role('link', name='Customers', exact=True).first.click()
    page.wait_for_url('**/customers')
    page.get_by_text('QA Customer 01', exact=False).first.wait_for()
    page.wait_for_function('document.scrollingElement.scrollHeight > innerHeight + 100')
    for fraction in [.27, .52, .77, 1]:
        page.evaluate('(fraction) => window.scrollTo(0, (document.scrollingElement.scrollHeight - innerHeight) * fraction)', fraction)
        page.wait_for_timeout(150)
    # Navigation through the live sidebar preserves and flushes the old screen.
    page.get_by_role('link', name='Properties', exact=True).first.click()
    page.wait_for_url('**/properties')
    page.wait_for_timeout(16000)
    assert batches and all(row['status'] == 201 for row in batches), batches
    token = page.evaluate("localStorage.getItem('bharath_access')")
    assert context.request.get(BASE + '/api/application-analytics/report/', headers={'Authorization': f'Bearer {token}'}).status == 403
    admin.get_by_role('button', name='Refresh reports').click()
    admin.get_by_text('No activity recorded for these filters', exact=True).wait_for(state='detached')
    admin.get_by_role('button', name='Individual user', exact=True).click()
    admin.get_by_label('Bharath ID', exact=True).fill('BP-QA-CONTRACTOR')
    admin.get_by_role('button', name='Search user', exact=True).click()
    admin.get_by_role('button', name='BP-QA-CONTRACTOR · CONTRACTOR', exact=True).click()
    admin.get_by_role('heading', name='Recent activity', exact=True).wait_for()
    admin_token = admin.evaluate("localStorage.getItem('bharath_access')")
    users = admin_context.request.get(BASE + '/api/application-analytics/users/?q=BP-QA-CONTRACTOR', headers={'Authorization': f'Bearer {admin_token}'}).json()
    response = admin_context.request.get(BASE + f"/api/application-analytics/report/?user={users[0]['id']}", headers={'Authorization': f'Bearer {admin_token}'})
    assert response.status == 200, response.text()
    report = response.json()
    kinds = {row['kind'] for row in report['timeline']}
    assert {'session_started', 'module_opened', 'screen_viewed', 'engagement', 'scroll'} <= kinds, kinds
    assert {25,50,75,100} <= {row['milestone'] for row in report['scroll']}, report['scroll']
    assert {'dashboard', 'customers', 'properties'} <= {row['module'] for row in report['timeline']}
    assert report['overview']['active_users'] == 1 and report['overview']['sessions'] == 1
    assert report['overview']['engaged_ms'] > 0
    for row in batches:
        payload = json.dumps(row['body']).lower()
        assert all(key not in payload for key in ['password', 'otp', '9000000201', 'qa customer', 'token'])
    admin.screenshot(path=str(OUTPUT / 'individual-desktop.png'))
    admin.get_by_role('button', name='Show all users', exact=True).click()
    admin.get_by_role('navigation', name='Analytics sections').get_by_role('button', name='Overview', exact=True).click()
    admin.get_by_role('heading', name='Usage over time', exact=True).wait_for()
    widths = []
    for width in [1440,768,430,390,360]:
        admin.set_viewport_size({'width': width, 'height': 1000})
        admin.wait_for_timeout(300)
        assert admin.evaluate('document.documentElement.scrollWidth <= innerWidth'), f'Overflow at {width}'
        admin.screenshot(path=str(OUTPUT / f'overview-{width}.png'))
        widths.append(width)
    admin.get_by_label('User role', exact=True).select_option('CUSTOMER')
    admin.get_by_role('button', name='Apply filters', exact=True).click()
    admin.get_by_text('No activity recorded for these filters', exact=True).wait_for()
    assert not errors, errors
    result = {'journey': 'PASS: login -> dashboard -> customers -> 25/50/75/100% scroll -> properties -> admin report', 'overview': report['overview'], 'scroll': report['scroll'], 'widths_without_horizontal_overflow': widths, 'ingestion_requests': len(batches), 'ingestion_statuses': [row['status'] for row in batches], 'browser_errors': errors}
    (OUTPUT / 'result.json').write_text(json.dumps(result, indent=2))
    print(json.dumps(result, indent=2))
    browser.close()
