from pathlib import Path
import sys
from playwright.sync_api import sync_playwright

out = Path(__file__).parent / 'step3-discount'
out.mkdir(exist_ok=True)
with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_page()
    page.set_default_timeout(7000)
    page.route('**/quotation-ui-audit', lambda route: route.fulfill(content_type='text/html', body='<html><body><div id="check"></div></body></html>'))
    for width in (list(map(int,sys.argv[1:])) or [360, 390, 490, 768, 1024, 1440]):
        for measured in [False, True]:
            page.set_viewport_size({'width': width, 'height': 900})
            page.goto('http://127.0.0.1:5173/quotation-ui-audit')
            page.evaluate('''async measured => {
              const Refresh = await import('/@react-refresh');
              Refresh.default.injectIntoGlobalHook(window);
              window.$RefreshReg$=()=>{}; window.$RefreshSig$=()=>type=>type;
              window.__vite_plugin_react_preamble_installed__=true;
              const {mountAudit}=await import('/src/preview/quotationAudit.mjs');
              await mountAudit('QuotationBuilder',{measured,review:true});
            }''', measured)
            discount = page.get_by_role('spinbutton', name='Line 1 discount', exact=True)
            discount.wait_for()
            discount.fill('10')
            assert discount.input_value() == '10'
            if width >= 768:
                assert discount.bounding_box()['width'] >= 64
                assert discount.evaluate('(e)=>e.getBoundingClientRect().right<=e.closest("td").getBoundingClientRect().right')
                assert page.locator('.qp-table th').nth(3).evaluate('(e)=>getComputedStyle(e).whiteSpace') == 'nowrap'
            assert page.get_by_role('button', name='Edit pricing for work item 1').count() == 0
            assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
            page.screenshot(path=str(out / f'{width}-{"sqft" if measured else "lumpsum"}.png'), full_page=True)
            print(f'{width}px {"sqft" if measured else "lumpsum"}: direct discount editing, no Edit pricing action, no page overflow')
    browser.close()
