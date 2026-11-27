"""Reference theme audit: actual components with isolated fixtures; no API writes."""
import json
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

BASELINE = '--baseline' in sys.argv
OUT = Path(__file__).parent / 'reference-theme' / ('before' if BASELINE else 'after')
OUT.mkdir(parents=True, exist_ok=True)
SCREENS = [
    ('ContractorDashboard', 'CONTRACTOR', '/dashboard'),
    ('Customers', 'CONTRACTOR', '/customers'),
    ('Properties', 'CONTRACTOR', '/properties'),
    ('CustomerDetail', 'CONTRACTOR', '/customers/999991'),
    ('Tasks', 'CONTRACTOR', '/tasks'),
    ('ContractorNetwork', 'CONTRACTOR', '/contractor-network'),
    ('Invoices', 'CONTRACTOR', '/invoices'),
    ('MasterServices', 'CONTRACTOR', '/master-services'),
    ('Settings', 'CONTRACTOR', '/settings'),
    ('Quotations', 'CONTRACTOR', '/quotations'),
    ('MeasurementCalculator', 'CONTRACTOR', '/measurement-calculator'),
    ('WorkSchedules', 'CONTRACTOR', '/work-schedules'),
    ('SubcontractWorkOrders', 'CONTRACTOR', '/subcontract-work-orders'),
    ('CallInbox', 'CONTRACTOR', '/call-inbox'),
    ('Jobs', 'CONTRACTOR', '/jobs'),
    ('Reports', 'CONTRACTOR', '/reports'),
    ('CustomerDashboard', 'CUSTOMER', '/customer-dashboard'),
    ('Dashboard', 'PAINTER', '/dashboard'),
    ('AdminDashboard', 'ADMIN', '/dashboard'),
    ('SupportWorkspace', 'SUPPORT', '/support-workspace'),
    ('Login', 'CONTRACTOR', '/login'),
    ('Register', 'CONTRACTOR', '/register'),
    ('ForgotPassword', 'CONTRACTOR', '/forgot-password'),
]
with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_page()
    page.set_default_timeout(15000)
    errors = []
    page.on('pageerror', lambda error: errors.append(str(error)))
    page.route('**/reference-theme-audit', lambda route: route.fulfill(content_type='text/html', body='<html><head><link href="https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap" rel="stylesheet"></head><body><div id="check"></div></body></html>'))
    widths = (390, 1440) if BASELINE or '--spot' in sys.argv or '--dashboards' in sys.argv else (360, 390, 430, 768, 1440)
    if '--matrix' in sys.argv:
        widths = (320, 375, 390, 428, 768, 1024, 1280, 1440)
    for width in widths:
        page.set_viewport_size({'width': width, 'height': 1000})
        page.goto('http://127.0.0.1:5173/reference-theme-audit')
        page.evaluate('''async()=>{
          const Refresh=await import('/@react-refresh');Refresh.default.injectIntoGlobalHook(window);
          window.$RefreshReg$=()=>{};window.$RefreshSig$=()=>type=>type;window.__vite_plugin_react_preamble_installed__=true;
          window.audit=await import('/src/preview/applicationUi/liveScreensAudit.mjs');
        }''')
        selected = SCREENS[:3] if BASELINE else [screen for screen in SCREENS if screen[0] in ('ContractorDashboard','Customers','CustomerDashboard')] if '--spot' in sys.argv else SCREENS
        if '--dashboards' in sys.argv:
            selected = [screen for screen in SCREENS if screen[0] in ('ContractorDashboard','CustomerDashboard','Dashboard','AdminDashboard')]
        for name, role, route in selected:
            print(width, name, flush=True)
            page.evaluate('args=>window.audit.mountLiveScreen(...args)', [name, role, route, 'en', 'default'])
            expect(page.locator('h1:visible,h2:visible').first).to_be_visible()
            page.wait_for_load_state('networkidle')
            assert page.evaluate('document.documentElement.scrollWidth<=innerWidth'), (width, name, 'overflow')
            if not BASELINE:
                assert 'Plus Jakarta Sans' in page.locator('body').evaluate('e=>getComputedStyle(e).fontFamily')
                if name in ('ContractorDashboard','CustomerDashboard','Dashboard','AdminDashboard'):
                    expect(page.locator('.dashboard-welcome-banner')).to_be_visible()
                if name not in ('Login', 'Register', 'ForgotPassword'):
                    expect(page.locator('.minimia-shell')).to_have_css('background-color', 'rgb(245, 247, 252)')
                    assert page.locator('.minimia-shell').evaluate('e=>getComputedStyle(e).getPropertyValue("--app-primary").trim()') == '#5740EC', (name, 'default colour')
                    expect(page.locator('.bp-workspace-nav')).to_have_css('background-color', 'rgb(13, 23, 54)')
                if name == 'ContractorDashboard':
                    expect(page.get_by_role('link', name='New quotation', exact=True).first).to_have_attribute('href', '/quotations/new')
                    expect(page.get_by_role('navigation', name='Service categories').get_by_role('link')).to_have_count(7)
                    assert page.locator('.contractor-service-art').evaluate_all('els=>els.every(e=>e.complete&&e.naturalWidth>0)'), 'Missing artwork'
                    if width < 768:
                        assert page.locator('.contractor-overview').evaluate('e=>getComputedStyle(e).gridTemplateColumns.split(" ").length') == 2
                        assert page.get_by_role('link', name='New quotation', exact=True).first.bounding_box()['width'] >= 120
            page.screenshot(path=str(OUT / f'{name}-{width}.png'), full_page=True)
        print(f'{width}px: screens checked', flush=True)
    if not BASELINE:
        # Explicit custom colours must survive the default-theme migration.
        page.evaluate('args=>window.audit.mountLiveScreen(...args)', ['Customers', 'CONTRACTOR', '/customers', 'en', 'custom'])
        page.wait_for_function('getComputedStyle(document.querySelector(".minimia-shell")).getPropertyValue("--app-primary").trim()==="#245B75"')
        page.screenshot(path=str(OUT / 'custom-theme-1440.png'), full_page=True)
        page.evaluate('args=>window.audit.mountLiveScreen(...args)', ['ContractorDashboard', 'CONTRACTOR', '/dashboard', 'en', 'default'])
        sidebar = page.locator('.bp-workspace-nav')
        expect(sidebar.get_by_role('button', name='Collapse sidebar', exact=True)).to_be_visible()
        sidebar.get_by_role('button', name='Collapse sidebar', exact=True).click()
        expect(page.locator('.bp-workspace-nav')).to_have_class(__import__('re').compile('is-rail'))
        sidebar.get_by_role('button', name='Expand sidebar', exact=True).click()
        page.screenshot(path=str(OUT / 'navigation-desktop-1440.png'), full_page=True)
        page.set_viewport_size({'width': 390, 'height': 844})
        opener = page.get_by_role('button', name='Open navigation', exact=True)
        opener.click()
        expect(page.get_by_role('dialog', name='Workspace navigation')).to_be_visible()
        page.screenshot(path=str(OUT / 'navigation-mobile-390.png'), full_page=True)
        page.keyboard.press('Escape')
        expect(page.get_by_role('dialog', name='Workspace navigation')).to_have_count(0)
        expect(opener).to_be_focused()
        if '--axe' in sys.argv:
            page.add_script_tag(url='https://cdnjs.cloudflare.com/ajax/libs/axe-core/4.10.3/axe.min.js')
            violations = page.evaluate("async()=> (await axe.run(document.querySelector('main'), {runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21aa']}})).violations.map(v=>({id:v.id,nodes:v.nodes.map(n=>n.target)}))")
            print('Dashboard accessibility', json.dumps(violations), flush=True)
            assert not violations, violations
        print('Font loaded:', page.evaluate('document.fonts.check(\'16px "Plus Jakarta Sans"\')'), flush=True)
    assert not errors, errors
    browser.close()
print('PASS reference theme:', 'baseline' if BASELINE else 'spot check and navigation' if '--spot' in sys.argv else f'four dashboards at {len(widths)} widths and navigation' if '--dashboards' in sys.argv else f'{len(SCREENS)} screens, {len(widths)} widths, all roles, local images, custom colours; no runtime errors')
