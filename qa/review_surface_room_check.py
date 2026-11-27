from pathlib import Path
import sys
from playwright.sync_api import sync_playwright
out=Path(__file__).parent/'review-surface-room'
out.mkdir(exist_ok=True)
with sync_playwright() as p:
    browser=p.chromium.launch()
    page=browser.new_page()
    page.set_default_timeout(9000)
    errors=[]
    page.on('pageerror',lambda error:errors.append(str(error)))
    page.route('**/review-scope-audit',lambda route:route.fulfill(content_type='text/html',body='<html><body><div id="check"></div></body></html>'))
    for width in (list(map(int,sys.argv[1:])) or [360,390,490,768,1440]):
        page.set_viewport_size({'width':width,'height':900})
        page.goto('http://127.0.0.1:5173/review-scope-audit')
        page.evaluate('''async()=>{
          const Refresh=await import('/@react-refresh');Refresh.default.injectIntoGlobalHook(window);
          window.$RefreshReg$=()=>{};window.$RefreshSig$=()=>type=>type;window.__vite_plugin_react_preamble_installed__=true;
          const {mountAudit}=await import('/src/preview/quotationAudit.mjs');await mountAudit('QuotationBuilder',{measured:true,review:true,generalService:true});
        }''')
        page.get_by_role('button',name='Preview quotation',exact=True).wait_for()
        if width<768:
            card=page.get_by_role('button',name='Open work item 1',exact=True)
            assert 'Room / Area: Bedroom 1' in card.inner_text()
            assert 'Walls' in card.inner_text()
            assert 'Surface Category:' not in card.inner_text()
            assert 'Brand: Not specified' in card.inner_text()
            assert 'No. of coats:' in card.inner_text()
            card.click()
            page.get_by_role('dialog').get_by_text('Bedroom 1',exact=True).wait_for()
            page.get_by_role('dialog').get_by_text('Walls',exact=True).wait_for()
            page.screenshot(path=str(out/f'{width}-details.png'))
            page.get_by_role('button',name='Close work item',exact=True).click()
        else:
            description=page.locator('.qp-description').inner_text()
            assert 'Wall crack repair' in description
            assert 'Bedroom 1' in page.locator('td[data-label="Room / Area & Surface"]').inner_text()
            assert 'Walls' in page.locator('td[data-label="Room / Area & Surface"]').inner_text()
            assert 'Brand: Not specified' in description
            assert 'Surface Category:' not in description
            assert 'No. of coats:' in description
            assert page.locator('.qp-table th').count()==10
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
        page.screenshot(path=str(out/f'{width}-review.png'),full_page=True)
        print(f'{width}px: actual Review & Finalize shows room and surface, no page overflow',flush=True)
    assert not errors,errors
    browser.close()
