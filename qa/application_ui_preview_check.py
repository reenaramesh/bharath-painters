"""UI-only checks against an isolated sample preview. Never writes to the API."""
from pathlib import Path
from playwright.sync_api import sync_playwright

OUT=Path(__file__).parent/'application-ui'
OUT.mkdir(exist_ok=True)
with sync_playwright() as p:
    browser=p.chromium.launch()
    page=browser.new_page()
    page.set_default_timeout(10000)
    errors=[]
    api_requests=[]
    page.on('pageerror',lambda e:errors.append(str(e)))
    page.on('request',lambda request:api_requests.append(request.url) if '/api/' in request.url else None)
    def view(name):
        if page.get_by_role('button',name='Open preview navigation',exact=True).is_visible():
            page.get_by_role('button',name='Open preview navigation',exact=True).click()
            page.get_by_role('dialog').get_by_role('button',name=name,exact=True).click()
        else:
            page.get_by_role('navigation',name='Preview screens').get_by_role('button',name=name,exact=True).click()
    for width in [360,390,430,490,768,1024,1440]:
        page.set_viewport_size({'width':width,'height':900})
        page.goto('http://127.0.0.1:5173/ui-preview.html')
        page.get_by_role('heading',name='Your workspace',exact=True).wait_for()
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth'),width
        page.screenshot(path=str(OUT/f'{width}-dashboard.png'),full_page=True)
        view('List & table')
        page.get_by_role('searchbox',name='Search sample customers').fill('Ananya')
        assert page.get_by_text('1 records',exact=True).is_visible()
        page.get_by_role('searchbox',name='Search sample customers').fill('')
        page.get_by_role('combobox',name='Status filter').select_option('ACTIVE')
        assert page.get_by_text('2 records',exact=True).is_visible()
        page.get_by_role('combobox',name='Status filter').select_option('ALL')
        page.screenshot(path=str(OUT/f'{width}-list.png'),full_page=True)
        page.get_by_role('button',name='Add sample',exact=True).click()
        page.get_by_role('button',name='Save sample',exact=True).click()
        assert page.get_by_text('Enter a customer name.',exact=True).is_visible()
        page.get_by_role('textbox',name='Customer name').fill('Preview Only Customer')
        page.get_by_role('textbox',name='Room / Property').fill('Preview Only Property')
        page.screenshot(path=str(OUT/f'{width}-popup.png'))
        page.get_by_role('button',name='Save sample',exact=True).click()
        assert page.get_by_role('dialog').count()==0
        page.get_by_role('button',name='Next sample page',exact=True).click()
        assert page.get_by_text('Page 2 of 2',exact=True).is_visible()
        view('Details')
        page.screenshot(path=str(OUT/f'{width}-detail.png'),full_page=True)
        view('Quotation')
        page.get_by_role('spinbutton',name='Line 1 discount',exact=True).fill('10')
        page.screenshot(path=str(OUT/f'{width}-quotation.png'),full_page=True)
        page.get_by_role('button',name='Sqft quotation',exact=True).click()
        page.get_by_role('button',name='Add Painting Item',exact=True).click()
        page.get_by_role('checkbox',name='Select surface Walls',exact=True).check()
        page.get_by_role('checkbox',name='Select surface Ceiling',exact=True).check()
        page.screenshot(path=str(OUT/f'{width}-painting-popup.png'))
        page.once('dialog',lambda d:d.accept())
        page.get_by_role('button',name='Cancel',exact=True).click()
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth'),width
        print(f'{width}px: dashboard/list/details/popups/quotation responsive checks passed',flush=True)
    for role in ['CUSTOMER','PAINTER','ADMIN','SUPPORT','CONTRACTOR']:
        page.get_by_role('combobox',name='Preview role').select_option(role)
        view('Dashboard')
        page.get_by_role('heading',name=f'{dict(CUSTOMER="Customer",PAINTER="Employee",ADMIN="Admin",SUPPORT="Support",CONTRACTOR="Contractor")[role]} modules').wait_for()
        page.screenshot(path=str(OUT/f'1440-{role.lower()}-dashboard.png'),full_page=True)
    page.get_by_role('combobox',name='Preview color theme').select_option('teal')
    assert page.locator('.preview-shell').evaluate('(e)=>getComputedStyle(e).getPropertyValue("--bp-brand").trim()')=='#245b75'
    view('Forms & popups')
    opener=page.get_by_role('button',name='Open sample popup',exact=True)
    opener.click()
    page.get_by_role('dialog').wait_for()
    assert page.evaluate('document.activeElement.tagName')=='H2'
    page.keyboard.press('Shift+Tab')
    assert page.get_by_role('button',name='Save sample',exact=True).evaluate('(e)=>e===document.activeElement')
    page.keyboard.press('Tab')
    assert page.get_by_role('button',name='Close dialog',exact=True).evaluate('(e)=>e===document.activeElement')
    page.keyboard.press('Escape')
    assert page.get_by_role('dialog').count()==0
    assert opener.evaluate('(e)=>e===document.activeElement')
    view('UI states')
    page.get_by_role('button',name='Error',exact=True).click()
    page.get_by_role('alert').get_by_role('button').click()
    page.get_by_text('No work scheduled yet',exact=True).wait_for()
    assert not errors,errors
    assert not api_requests,api_requests
    print('All role previews rendered; no API requests or browser runtime errors.',flush=True)
    browser.close()
