from pathlib import Path
from playwright.sync_api import sync_playwright

out = Path(__file__).parent / 'pricing-columns'
out.mkdir(exist_ok=True)
headers = ['Service / Product Category','Room / Area & Surface','Painting Process','Description','Brand / Product','Coats','Sqft','Rate','Total']
with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_page()
    errors = []
    page.on('pageerror', lambda error: (errors.append(str(error)),print(str(error),flush=True)))
    page.route('**/pricing-columns-audit', lambda route: route.fulfill(content_type='text/html',body='<html><body><div id="check"></div></body></html>'))
    for width in [360,390,430,768,1440]:
        page.set_viewport_size({'width':width,'height':900})
        page.goto('http://127.0.0.1:5173/pricing-columns-audit')
        page.evaluate('''async () => {
          const Refresh=await import('/@react-refresh');Refresh.default.injectIntoGlobalHook(window);
          window.$RefreshReg$=()=>{};window.$RefreshSig$=()=>type=>type;window.__vite_plugin_react_preamble_installed__=true;
          const {mountPricingColumnsAudit}=await import('/src/preview/pricingColumnsAudit.mjs');mountPricingColumnsAudit();
        }''')
        page.get_by_role('heading',name='Editable Pricing').wait_for()
        if width >= 768:
            assert page.locator('thead th').all_text_contents()[:9] == headers
            assert page.locator('[data-label="Brand / Product"] span').inner_text() == 'Asian Paints'
            assert page.locator('[data-label="Brand / Product"] small').inner_text() == 'Premium Emulsion'
            assert page.locator('[data-label="Coats"]').inner_text() == '2'
            assert page.locator('.qp-ordered-table input').count() == 0
            assert page.locator('[data-label="Sqft"]').inner_text() == '330'
            assert '20.00' in page.locator('[data-label="Rate"]').inner_text()
            buttons = page.locator('.qp-ordered-table .qp-item-actions button').all()
            positions = [button.bounding_box() for button in buttons]
            assert max(box['y'] for box in positions) - min(box['y'] for box in positions) < 2
            assert page.locator('.qp-ordered-table tbody tr').bounding_box()['height'] < 100
            page.screenshot(path=str(out/f'{width}-pricing.png'),full_page=True)
            assert page.get_by_label('Edit pricing for work item 1',exact=True).count() == 0
            page.get_by_label('Edit specifications for work item 1',exact=True).click()
        else:
            assert page.locator('.qp-ordered-mobile dt').all_text_contents() == headers
            page.screenshot(path=str(out/f'{width}-pricing.png'),full_page=True)
            assert page.get_by_label('Edit pricing for work item 1',exact=True).count() == 0
            page.get_by_label('Edit specifications for work item 1',exact=True).click()
        assert page.evaluate('window.__pricingEdited') == 1
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        print(f'{width}px: order, paint-only values, pricing edits, discount/unit access and overflow passed',flush=True)
    assert not errors,errors
    browser.close()
