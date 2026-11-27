from pathlib import Path
import sys
from playwright.sync_api import sync_playwright
out=Path(__file__).parent/'lumpsum-surface-category'
out.mkdir(exist_ok=True)
with sync_playwright() as p:
    browser=p.chromium.launch()
    page=browser.new_page()
    page.set_default_timeout(9000)
    errors=[]
    page.on('pageerror',lambda error:errors.append(str(error)))
    page.route('**/lumpsum-surface-audit',lambda route:route.fulfill(content_type='text/html',body='<html><body><div id="check"></div></body></html>'))
    for width in (list(map(int,sys.argv[1:])) or [360,390,490,768,1440]):
        page.set_viewport_size({'width':width,'height':900})
        page.goto('http://127.0.0.1:5173/lumpsum-surface-audit')
        page.evaluate('''async()=>{
          const Refresh=await import('/@react-refresh');Refresh.default.injectIntoGlobalHook(window);
          window.$RefreshReg$=()=>{};window.$RefreshSig$=()=>type=>type;window.__vite_plugin_react_preamble_installed__=true;
          const {mountAudit}=await import('/src/preview/quotationAudit.mjs');await mountAudit('QuotationBuilder');
        }''')
        page.get_by_role('button',name='Continue',exact=True).click()
        page.get_by_role('button',name='Add Item',exact=True).click()
        surface=page.get_by_role('combobox',name='Lumpsum Surface Category',exact=True)
        surface.wait_for()
        assert surface.locator('option[value=WALL]').count()==1
        assert surface.locator('option[value="OTHER:Texture Walls"]').count()==1
        page.get_by_role('dialog').locator('.qp-line-popup-body').evaluate('(e)=>e.scrollTop=0')
        page.screenshot(path=str(out/f'{width}-add-item.png'))
        page.once('dialog',lambda dialog:dialog.accept())
        page.get_by_role('button',name='Delete editor item',exact=True).click()
        page.get_by_role('button',name='Open work item 1',exact=True).click()
        page.get_by_role('button',name='Edit work item 1',exact=True).click()
        surface=page.get_by_role('combobox',name='Lumpsum Surface Category',exact=True)
        surface.select_option('WALL')
        dialog=page.get_by_role('dialog')
        quantity=dialog.get_by_role('spinbutton',name='Quantity',exact=False).input_value()
        rate=dialog.get_by_role('spinbutton',name='Rate',exact=False).input_value()
        page.get_by_role('button',name='Save Item',exact=True).click()
        assert 'Walls' in page.locator('.lsq-work-items').inner_text()
        assert 'Surface Category:' not in page.locator('.lsq-work-items').inner_text()
        if width >= 1024:
            headers=page.locator('.lsq-desktop-table th').all_text_contents()
            assert 'Room / Area & Surface' in headers
            assert 'Service / Product details' in headers
            assert len(headers)==9
            details=page.locator('.lsq-desktop-table tbody tr').first.locator('td').nth(3).inner_text()
            assert 'Brand:' in details and 'No. of coats:' in details
        else:
            details=page.locator('.lsq-card-list').inner_text()
            assert 'Brand:' in details and 'No. of coats:' in details
        page.screenshot(path=str(out/f'{width}-summary.png'),full_page=True)
        page.get_by_role('button',name='Open work item 1',exact=True).click()
        page.get_by_role('dialog').get_by_text('Walls',exact=True).wait_for()
        page.get_by_role('button',name='Edit work item 1',exact=True).click()
        assert page.get_by_role('combobox',name='Lumpsum Surface Category',exact=True).input_value()=='WALL'
        dialog=page.get_by_role('dialog')
        assert dialog.get_by_role('spinbutton',name='Quantity',exact=False).input_value()==quantity
        assert dialog.get_by_role('spinbutton',name='Rate',exact=False).input_value()==rate
        dialog.locator('.qp-line-popup-body').evaluate('(e)=>e.scrollTop=0')
        page.screenshot(path=str(out/f'{width}-edit-item.png'))
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
        print(f'{width}px: Add/Edit surface field, save, detail display, retained choice and pricing passed',flush=True)
    assert not errors,errors
    browser.close()
