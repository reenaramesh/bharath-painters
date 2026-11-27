from pathlib import Path
from playwright.sync_api import sync_playwright
out=Path(__file__).parent/'general-service-surface'
out.mkdir(exist_ok=True)
with sync_playwright() as p:
    browser=p.chromium.launch()
    page=browser.new_page()
    page.set_default_timeout(8000)
    errors=[]
    page.on('pageerror',lambda error:errors.append(str(error)))
    page.route('**/general-service-audit',lambda route:route.fulfill(content_type='text/html',body='<html><body><div id="check"></div></body></html>'))
    for width in [360,390,490,768,1440]:
        page.set_viewport_size({'width':width,'height':900})
        page.goto('http://127.0.0.1:5173/general-service-audit')
        page.evaluate('''async()=>{
          const Refresh=await import('/@react-refresh');Refresh.default.injectIntoGlobalHook(window);
          window.$RefreshReg$=()=>{};window.$RefreshSig$=()=>type=>type;window.__vite_plugin_react_preamble_installed__=true;
          const {mountPaintingAudit}=await import('/src/preview/paintingItemAudit.mjs');mountPaintingAudit();
        }''')
        page.get_by_role('button',name='Add General Service',exact=True).click()
        surface=page.get_by_role('combobox',name='General Service Surface Category',exact=True)
        assert surface.locator('option').evaluate_all('(options)=>options.map(option=>option.value)')==['','WALL','OTHER:Texture Walls','CEILING','OTHER']
        surface.select_option('WALL')
        page.get_by_role('textbox',name='Description',exact=True).fill('Prepare and repair the measured wall surface')
        page.get_by_role('spinbutton',name='Quantity',exact=True).fill('2')
        page.get_by_role('spinbutton',name='Assignment rate',exact=True).fill('10')
        page.get_by_role('dialog').locator('.gq-dialog-body').evaluate('(e)=>e.scrollTop=0')
        page.screenshot(path=str(out/f'{width}-popup.png'))
        page.get_by_role('button',name='Save General Service',exact=True).click()
        page.wait_for_function('window.__paintingState.services.length===1')
        assert page.evaluate('window.__paintingState.services[0].surface')=='WALL'
        assert page.evaluate('window.__paintingState.services[0].quantity')==2
        assert page.evaluate('window.__paintingState.rates[window.__paintingState.services[0].id]')=='10'
        page.get_by_role('button',name='Edit',exact=True).click()
        assert page.get_by_role('combobox',name='General Service Surface Category',exact=True).input_value()=='WALL'
        assert page.get_by_role('spinbutton',name='Quantity',exact=True).input_value()=='2'
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
        print(f'{width}px: category choices, save, edit retention, unchanged quantity/rate and overflow passed',flush=True)
    assert not errors,errors
    browser.close()
