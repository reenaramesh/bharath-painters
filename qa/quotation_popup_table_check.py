from pathlib import Path
from playwright.sync_api import sync_playwright

out=Path(__file__).parent/'quotation-popup-table'
out.mkdir(exist_ok=True)
with sync_playwright() as p:
    browser=p.chromium.launch()
    page=browser.new_page()
    page.set_default_timeout(7000)
    page.route('**/quotation-ui-audit',lambda route:route.fulfill(content_type='text/html',body='<html><body><div id="check"></div></body></html>'))
    def mount(measured=False,review=False):
        page.goto('http://127.0.0.1:5173/quotation-ui-audit')
        page.evaluate('''async options=>{
          const Refresh=await import('/@react-refresh');Refresh.default.injectIntoGlobalHook(window);
          window.$RefreshReg$=()=>{};window.$RefreshSig$=()=>type=>type;window.__vite_plugin_react_preamble_installed__=true;
          const {mountAudit}=await import('/src/preview/quotationAudit.mjs');await mountAudit('QuotationBuilder',options);
        }''',{'measured':measured,'review':review})
        page.get_by_role('button',name='Continue',exact=True).wait_for() if not review else page.get_by_role('button',name='Preview quotation',exact=True).wait_for()
    for width in [360,390,430,490,768,1024,1440]:
        page.set_viewport_size({'width':width,'height':900})
        mount()
        page.get_by_role('button',name='Continue',exact=True).click()
        page.locator('.lsq-work-items').wait_for()
        assert page.locator('.lsq-desktop-table').is_visible() == (width>=1024)
        assert page.locator('.lsq-card-list').is_visible() == (width<1024)
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
        page.screenshot(path=str(out/f'{width}-services.png'),full_page=True)
        page.get_by_role('button',name='Open work item 1',exact=True).click()
        page.get_by_role('dialog').wait_for()
        page.screenshot(path=str(out/f'{width}-view-item.png'))
        mount(measured=True)
        page.get_by_role('button',name='Continue',exact=True).click()
        page.locator('button').filter(has_text='Create Paint Areas').click()
        page.get_by_role('dialog').wait_for()
        assert page.get_by_text('Select surfaces, then choose rooms.',exact=False).count()==0
        assert page.get_by_role('checkbox',name='Select Walls',exact=True).count()==1
        page.screenshot(path=str(out/f'{width}-paint-areas.png'))
        mount(measured=True,review=True)
        if width<768:
            page.get_by_role('button',name='Open work item 1',exact=True).click()
            page.get_by_role('heading',name='Quantity & rate',exact=True).wait_for()
            assert page.get_by_role('spinbutton',name='Line 1 quantity',exact=True).get_attribute('readonly') is not None
            page.get_by_role('spinbutton',name='Line 1 rate',exact=True).fill('20')
            assert page.get_by_role('spinbutton',name='Line 1 rate',exact=True).input_value()=='20'
            page.screenshot(path=str(out/f'{width}-interior-item.png'))
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
        print(f'{width}px: responsive services, view popup, surface picker, pricing checks passed',flush=True)
    browser.close()
