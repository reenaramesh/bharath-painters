"""Frontend-only QA fixtures. All API traffic is intercepted; no database writes.

Screenshots show explicitly synthetic QA records, never production analytics/data.
Run against the existing Vite server: <python> qa/contractor_saas_pilot_check.py
"""
import json
import os
from collections import Counter
from datetime import date
from pathlib import Path
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright

BASE = os.environ.get('PILOT_QA_URL', 'http://127.0.0.1:5181')
OUT = Path(__file__).parent / 'contractor-saas-pilot'
OUT.mkdir(exist_ok=True)
YEAR = date.today().year
USER = {'id': 99102, 'role': 'CONTRACTOR', 'first_name': 'Ravi', 'mobile': '+919876543210', 'is_verified': True, 'verification_status': 'VERIFIED', 'preferred_language': 'en'}
CRM = {
    'contractor_name': 'Ravi', 'counts': {'customers': 24, 'active_leads': 7, 'properties': 18, 'quotations': 32, 'quotation_value': 1480000, 'due_tasks': 0, 'unread_messages': 2, 'new_requests': 1, 'active_applicators': 6},
    'profile_completion': {'percent': 100},
    'pipeline': [{'status': 'NEW', 'label': 'New leads', 'count': 7}, {'status': 'IN_PROGRESS', 'label': 'In progress', 'count': 11}, {'status': 'COMPLETED', 'label': 'Completed', 'count': 6}],
    'recent_quotations': [{'id': 7001, 'property': 'QA · Lakeview residence', 'customer': 'QA Customer', 'number': 'QA-2026-032', 'status': 'DRAFT', 'amount': 84000}, {'id': 7002, 'property': 'QA · Office refresh', 'customer': 'QA Client', 'number': 'QA-2026-031', 'status': 'ACCEPTED', 'amount': 126000}],
    'recent_customers': [{'id': 711, 'name': 'QA Customer', 'city': 'Bengaluru', 'status': 'NEW'}],
    'site_visits': [{'id': 71, 'customer_id': 711, 'customer_name': 'QA Customer', 'property_name': 'QA · Lakeview residence', 'scheduled_date': date.today().isoformat(), 'scheduled_time': '10:30:00'}],
    'tasks': [], 'new_requests': [],
}
REVENUE = {'year': YEAR, 'total_collected': 465000, 'advance_received': 125000, 'invoice_payments': 340000, 'outstanding': 98000, 'receipts': [{'date': f'{YEAR}-{month:02}-10', 'amount': amount} for month, amount in [(1, 25000), (2, 40000), (3, 18000), (4, 60000), (5, 42000), (6, 80000), (7, 45000), (8, 55000), (9, 65000), (10, 35000)]]}


def run():
    expect.set_options(timeout=20000)
    errors, unexpected, report = [], [], []
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(viewport={'width': 1440, 'height': 1050}, reduced_motion='reduce')
        context.add_init_script("if(!localStorage.getItem('bharath_user')){localStorage.setItem('bharath_user',JSON.stringify(%s));localStorage.setItem('bharath_access','frontend-qa-only');}" % json.dumps(USER))
        page = context.new_page()
        page.set_default_timeout(15000)
        page.set_default_navigation_timeout(60000)
        page.on('pageerror', lambda error: errors.append(str(error)))
        state = {'mode': 'populated', 'fail_feeds': False, 'role': 'CONTRACTOR'}
        calls = Counter()

        def api(route):
            path = urlsplit(route.request.url).path
            if not path.startswith('/api/'):
                return route.continue_()
            calls[path] += 1
            if route.request.method != 'GET':
                # Analytics sends are captured locally too, never passed through.
                if path != '/api/application-analytics/events/':
                    unexpected.append((route.request.method, path))
                return route.fulfill(json={'accepted': 0})
            data = []
            if path.endswith('/accounts/me/'):
                data = {**USER, 'role': state['role']}
            elif path.endswith('/accounts/contractor-profile/'):
                data = {**USER, 'company_name': 'QA · Bharath Studio'}
            elif path.endswith('/accounts/menu-visibility/'):
                data = {}
            elif path.endswith('/contractor-crm/dashboard/'):
                if state['mode'] == 'error':
                    return route.fulfill(status=503, json={'detail': 'QA unavailable'})
                if state['mode'] == 'loading':
                    return route.abort()
                data = CRM if state['mode'] != 'empty' else {'contractor_name': 'Ravi', 'counts': {}, 'profile_completion': {'percent': 100}}
            elif path.endswith('/billing/me/'):
                data = {'plan': {'name': 'QA Plan'}, 'subscription': None}
            elif path.endswith('/billing/contractor-revenue/'):
                data = REVENUE if state['mode'] != 'empty' else {**REVENUE, 'receipts': [], 'total_collected': 0, 'advance_received': 0, 'invoice_payments': 0, 'outstanding': 0}
            elif path.endswith('/jobs/list/'):
                if state['fail_feeds']:
                    return route.fulfill(status=503, json={})
                data = {'jobs': [{'id': 51, 'title': 'QA · Interior painting team', 'city': 'Bengaluru', 'status': 'OPEN'}] if state['mode'] != 'empty' else []}
            elif path.endswith('/quotations/activity-logs/'):
                if state['fail_feeds']:
                    return route.fulfill(status=503, json={})
                data = [{'id': 81, 'action_display': 'Created quotation', 'module': 'Quotations', 'created_at': f'{YEAR}-10-28T10:30:00Z', 'description': 'PRIVATE_QA_CONTENT_NEVER_RENDER'}] if state['mode'] != 'empty' else []
            elif path.endswith('/quotations/notifications/'):
                data = {'results': [], 'unread_count': 0}
            elif path.endswith('/quotations/invoices/'):
                data = {'count': 0, 'results': []}
            elif path.endswith('/jobs/applicator-dashboard/'):
                data = {}
            return route.fulfill(json=data)

        # Intercept all hosts and every API method. Never contact Django.
        page.route('**/api/**', api)
        page.goto(BASE + '/dashboard', wait_until='domcontentloaded')
        page.wait_for_load_state('networkidle', timeout=60000)
        try:
            expect(page.get_by_role('heading', name='Namaste, Ravi')).to_be_visible(timeout=20000)
        except Exception:
            page.screenshot(path=str(OUT / 'initial-failure.png'), full_page=True)
            print('Initial UI:', page.locator('body').inner_text()[:2500], flush=True)
            print('Errors:', errors, 'API calls:', dict(calls), flush=True)
            raise
        expect(page.get_by_role('heading', name='Recent jobs', exact=True)).to_be_visible()
        expect(page.locator('.pilot-feed-row').filter(has_text='Interior painting team')).to_have_count(1)
        assert 'PRIVATE_QA_CONTENT' not in page.locator('body').inner_text()
        expect(page.locator('.premium-dashboard-metric__value').first).to_have_text('2424')  # visual + SR copy
        assert page.locator('.premium-dashboard-revenue-bar-track[aria-label="Nov: ₹0"]').count() == 1
        assert page.locator('.premium-dashboard-revenue-bar').nth(10).evaluate('(el)=>el.getBoundingClientRect().height') == 0
        assert page.locator('.pilot-dashboard').evaluate('(el)=>getComputedStyle(el).animationName') == 'none'
        page.screenshot(path=str(OUT / 'desktop-1440.png'), full_page=True)
        page.screenshot(path=str(OUT / 'desktop-1440-fold.png'))
        # Sidebar rail/search still work.
        page.get_by_role('button', name='Collapse sidebar', exact=True).first.click()
        expect(page.locator('.bp-workspace-nav')).to_have_class(__import__('re').compile('is-rail'))
        page.get_by_role('button', name='Expand sidebar', exact=True).first.click()
        page.get_by_role('searchbox', name='Search menu', exact=True).fill('quotation')
        expect(page.locator('.ws-nav-link[href="/quotations"]')).to_be_visible()
        page.get_by_role('searchbox', name='Search menu', exact=True).fill('')
        page.get_by_role('button', name='Refresh contractor dashboard').click()
        expect(page.get_by_role('status').filter(has_text='Workspace updated successfully.')).to_be_visible()
        page.screenshot(path=str(OUT / 'refresh-success.png'))
        page.reload()
        page.wait_for_load_state('networkidle')

        for width in (360, 390, 430, 768):
            page.set_viewport_size({'width': width, 'height': 900})
            page.evaluate('scrollTo(0,0)')
            assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'), f'overflow at {width}'
            expect(page.get_by_role('heading', name='Namaste, Ravi')).to_be_visible()
            if width < 768:
                expect(page.get_by_role('navigation', name='Mobile quick navigation')).to_be_visible()
                assert page.locator('.contractor-dashboard__metrics').evaluate('(el)=>getComputedStyle(el).gridTemplateColumns.split(" ").length') == 2
                labels = page.locator('.bp-mobile-nav-item > span:last-child').evaluate_all('(els)=>els.map(el=>({text:el.textContent,width:el.clientWidth,scroll:el.scrollWidth,font:getComputedStyle(el).fontSize,padding:getComputedStyle(el.parentElement).padding,widthParent:el.parentElement.clientWidth}))')
                assert all(label['scroll'] <= label['width'] for label in labels), f'truncated mobile label at {width}: {labels}'
            page.screenshot(path=str(OUT / f'mobile-{width}.png'), full_page=True)
            page.screenshot(path=str(OUT / f'mobile-{width}-fold.png'))
            report.append({'width': width, 'horizontal_overflow': False})
        if os.environ.get('PILOT_QA_VISUAL_ONLY') == '1':
            browser.close()
            print('PASS final visual screenshots at 1440/360/390/430/768px, with readable mobile labels and no overflow.')
            return
        print('PASS desktop and 360/390/430/768px layouts, labels, rail/search and successful refresh.', flush=True)
        page.set_viewport_size({'width': 390, 'height': 900})
        opener = page.get_by_role('button', name='Open navigation', exact=True)
        opener.click()
        expect(page.get_by_role('dialog', name='Workspace navigation')).to_be_visible()
        page.screenshot(path=str(OUT / 'mobile-navigation-390.png'))
        page.keyboard.press('Escape')
        expect(opener).to_be_focused()
        # Empty state / real zero bars.
        state['mode'] = 'empty'
        page.reload()
        page.wait_for_load_state('networkidle')
        expect(page.get_by_text('No quotations yet', exact=True)).to_be_visible()
        expect(page.get_by_text('No current jobs', exact=True)).to_be_visible()
        assert all(height == 0 for height in page.locator('.premium-dashboard-revenue-bar').evaluate_all('(els)=>els.map(el=>el.getBoundingClientRect().height)'))
        page.screenshot(path=str(OUT / 'empty-mobile-390.png'), full_page=True)
        state['mode'] = 'error'
        page.reload()
        expect(page.get_by_role('alert').filter(has_text='CRM dashboard could not be loaded.')).to_be_visible()
        page.screenshot(path=str(OUT / 'error-mobile-390.png'))
        state['mode'] = 'populated'
        page.get_by_role('button', name='Retry', exact=True).click()
        expect(page.get_by_role('heading', name='Namaste, Ravi')).to_be_visible()
        # A failed refresh retains prior business data and does not claim success.
        state['mode'] = 'error'
        page.get_by_role('button', name='Refresh contractor dashboard').click()
        expect(page.get_by_role('alert').filter(has_text='CRM dashboard could not be loaded.')).to_be_visible()
        expect(page.get_by_role('heading', name='Namaste, Ravi')).to_be_visible()
        assert 'Workspace updated successfully.' not in page.locator('body').inner_text()
        state['mode'] = 'populated'
        state['fail_feeds'] = True
        page.reload()
        expect(page.get_by_role('alert').filter(has_text='Jobs could not be loaded.')).to_be_visible(timeout=20000)
        state['fail_feeds'] = False
        page.get_by_role('button', name='Retry recent jobs').click()
        expect(page.locator('.pilot-feed-row').filter(has_text='Interior painting team')).to_be_visible()
        print('PASS empty/error/retry, failed-refresh retention and independent feed recovery.', flush=True)
        # Exercise loading without timers or any request escaping to the backend.
        held_dashboard_requests = []
        def hold_dashboard(route):
            held_dashboard_requests.append(route)
        page.route('**/api/quotations/contractor-crm/dashboard/', hold_dashboard)
        page.reload(wait_until='domcontentloaded')
        expect(page.get_by_role('status', name='Loading contractor dashboard')).to_be_visible()
        page.screenshot(path=str(OUT / 'loading-mobile-390.png'))
        for request in held_dashboard_requests:
            request.fulfill(json=CRM)
        expect(page.get_by_role('heading', name='Namaste, Ravi')).to_be_visible()
        page.unroute('**/api/quotations/contractor-crm/dashboard/', hold_dashboard)
        page.wait_for_load_state('networkidle')
        # Motion-enabled entrance is finite; no perpetual decorative animation.
        page.emulate_media(reduced_motion='no-preference')
        page.reload()
        expect(page.get_by_role('heading', name='Namaste, Ravi')).to_be_visible()
        page.wait_for_timeout(600)  # known 480ms entrance + statistic animation
        assert page.locator('.pilot-dashboard').evaluate('(el)=>getComputedStyle(el).animationIterationCount') == '1'
        print('PASS loading recovery and reduced/enabled motion.', flush=True)
        page.screenshot(path=str(OUT / 'motion-complete-390.png'))
        # Other roles do not receive the Contractor pilot shell.
        state['role'] = 'PAINTER'
        page.evaluate("localStorage.setItem('bharath_user',JSON.stringify({...JSON.parse(localStorage.getItem('bharath_user')),role:'PAINTER'}))")
        page.reload()
        page.wait_for_load_state('networkidle')
        assert page.locator('.bp-saas-pilot').count() == 0
        assert not errors, errors
        assert not unexpected, unexpected
        page.unroute_all(behavior='ignoreErrors')
        browser.close()
    (OUT / 'verification.json').write_text(json.dumps({'screens': report, 'page_errors': errors, 'unexpected_mutations': unexpected, 'api_calls_intercepted': dict(calls), 'data_source': 'Synthetic frontend-only QA fixtures; no Django/database contact'}, indent=2), encoding='utf-8')
    print('PASS Contractor pilot: responsive, navigation, refresh, empty/error/retry, reduced motion, privacy, role scope; all API traffic intercepted.')


if __name__ == '__main__':
    run()
