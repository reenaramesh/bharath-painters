from pathlib import Path
from playwright.sync_api import sync_playwright, expect

out=Path(__file__).parent/'quotation-live-required-fields'
out.mkdir(exist_ok=True)
with sync_playwright() as p:
    browser=p.chromium.launch()
    page=browser.new_page()
    page.set_default_timeout(8000)
    errors=[]
    page.on('pageerror',lambda error:errors.append(str(error)))
    page.route('**/required-fields-audit',lambda route:route.fulfill(content_type='text/html',body='<html><body><div id="check"></div></body></html>'))
    for width in [390,1440]:
        page.set_viewport_size({'width':width,'height':1000})
        page.goto('http://127.0.0.1:5173/required-fields-audit')
        page.evaluate('''async()=>{
          const Refresh=await import('/@react-refresh');Refresh.default.injectIntoGlobalHook(window);
          window.$RefreshReg$=()=>{};window.$RefreshSig$=()=>type=>type;window.__vite_plugin_react_preamble_installed__=true;
          const {mountPaintingAudit}=await import('/src/preview/paintingItemAudit.mjs');mountPaintingAudit();
        }''')
        page.get_by_role('button',name='Add Painting Item',exact=True).click()
        product=page.get_by_role('combobox',name='Product',exact=True)
        rate=page.get_by_role('spinbutton',name='Rate',exact=True)
        expect(product).to_have_attribute('aria-invalid','true')
        expect(rate).to_have_attribute('aria-invalid','true')
        assert page.get_by_role('combobox',name='Brand',exact=True).get_attribute('aria-invalid') is None
        page.get_by_role('checkbox',name='Select surface Walls',exact=True).check()
        expect(page.get_by_role('group',name='Rooms',exact=True)).to_have_attribute('aria-invalid','true')
        page.get_by_role('checkbox',name='Select Bedroom 1',exact=True).check()
        assert page.get_by_role('group',name='Rooms',exact=True).get_attribute('aria-invalid') is None
        product.select_option('__custom__')
        new_product=page.get_by_role('textbox',name='New Product',exact=True)
        expect(new_product).to_have_attribute('aria-invalid','true')
        new_product.fill('Custom emulsion')
        assert new_product.get_attribute('aria-invalid') is None
        product.select_option('1')
        assert product.get_attribute('aria-invalid') is None
        rate.fill('0')
        assert rate.get_attribute('aria-invalid') is None
        rate.fill('')
        expect(rate).to_have_attribute('aria-invalid','true')
        page.locator('.gq-painting-specs').scroll_into_view_if_needed()
        page.screenshot(path=str(out/f'{width}-painting-required.png'))
        rate.fill('20')
        page.get_by_role('button',name='Add to Quotation',exact=True).click()
        page.get_by_role('button',name='Add Services',exact=True).click()
        description=page.get_by_role('textbox',name='Description',exact=True)
        quantity=page.get_by_role('spinbutton',name='Quantity',exact=True)
        rate=page.get_by_role('spinbutton',name='Assignment rate',exact=True)
        expect(description).to_have_attribute('aria-invalid','true')
        expect(rate).to_have_attribute('aria-invalid','true')
        description.fill('Replace pipe and check leaks.')
        assert description.get_attribute('aria-invalid') is None
        quantity.fill('')
        expect(quantity).to_have_attribute('aria-invalid','true')
        quantity.fill('0')
        expect(quantity).to_have_attribute('aria-invalid','true')
        quantity.fill('2')
        assert quantity.get_attribute('aria-invalid') is None
        rate.fill('0')
        assert rate.get_attribute('aria-invalid') is None
        page.get_by_role('dialog').locator('.gq-dialog-body').evaluate('e=>e.scrollTop=0')
        page.screenshot(path=str(out/f'{width}-general-required.png'))
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
        print(f'{width}px: live required feedback, custom products, optional brand and explicit zero rates passed',flush=True)
    assert not errors,errors
    browser.close()
