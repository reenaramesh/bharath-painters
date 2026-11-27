from pathlib import Path
from playwright.sync_api import sync_playwright, expect

out = Path(__file__).parent / 'general-service-layout'
out.mkdir(exist_ok=True)
with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_page()
    page.set_default_timeout(8000)
    errors = []
    page.on('pageerror', lambda error: errors.append(str(error)))
    page.route('**/general-service-layout-audit', lambda route: route.fulfill(content_type='text/html', body='<html><body><div id="check"></div></body></html>'))
    for width in [360,390,430,768,1440]:
        page.set_viewport_size({'width':width,'height':900})
        page.goto('http://127.0.0.1:5173/general-service-layout-audit')
        page.evaluate('''async () => {
          const Refresh = await import('/@react-refresh'); Refresh.default.injectIntoGlobalHook(window);
          window.$RefreshReg$ = () => {}; window.$RefreshSig$ = () => type => type; window.__vite_plugin_react_preamble_installed__ = true;
          const {mountPaintingAudit} = await import('/src/preview/paintingItemAudit.mjs'); mountPaintingAudit();
        }''')
        page.get_by_role('button',name='Add Services',exact=True).click()
        page.wait_for_function("getComputedStyle(document.querySelector('.gq-general-service-fields')).display === 'grid'")
        page.evaluate('() => document.fonts.ready.then(() => true)')
        boxes = page.locator('.gq-general-service-fields').evaluate('''grid => ({
          grid:grid.getBoundingClientRect().toJSON(),
          selects:[...grid.querySelectorAll('select')].map(e => e.getBoundingClientRect().toJSON()),
          description:grid.querySelector('textarea').getBoundingClientRect().toJSON()
        })''')
        assert len(boxes['selects']) == 7
        for index in [0,2]:
            left, right = boxes['selects'][index:index+2]
            assert abs(left['y'] - right['y']) < 2, f'{width}: pair {index} not aligned'
            assert left['x'] + left['width'] <= right['x'], f'{width}: overlapping controls'
        assert max(boxes['selects'][index]['y'] for index in [4,5,6])-min(boxes['selects'][index]['y'] for index in [4,5,6]) < 2
        assert boxes['selects'][4]['x']+boxes['selects'][4]['width'] <= boxes['selects'][5]['x']
        assert boxes['selects'][5]['x']+boxes['selects'][5]['width'] <= boxes['selects'][6]['x']
        assert abs(boxes['description']['width'] - boxes['grid']['width']) < 2
        page.get_by_label('Service / Product Category',exact=True).select_option('5')
        page.get_by_label('Room / Area',exact=True).select_option('1')
        page.get_by_label('General Service Surface Category',exact=True).select_option('WALL')
        page.get_by_label('Brand',exact=True).select_option('2')
        page.get_by_label('Product',exact=True).select_option('7')
        page.get_by_label('Unit / MOU',exact=True).select_option('2')
        page.get_by_label('No. of coats',exact=True).select_option('3')
        page.get_by_role('textbox',name='Description',exact=True).fill('Replace plumbing pipe and check for leaks.')
        page.get_by_label('Quantity',exact=True).fill('2')
        page.get_by_label('Assignment rate',exact=True).fill('150')
        assert page.get_by_role('dialog').get_by_text('Amount: ₹300.00',exact=True).is_visible()
        page.locator('.gq-dialog-body').evaluate('e => e.scrollTop=0')
        page.screenshot(path=str(out/f'{width}-dropdowns.png'))
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        page.get_by_role('button',name='Save Service',exact=True).click()
        expect(page.get_by_role('dialog')).to_have_count(0)
        page.get_by_role('button',name=__import__('re').compile('^Actions for ')).first.click()
        page.get_by_role('menuitem',name='Edit',exact=True).click()
        expect(page.get_by_role('textbox',name='Description',exact=True)).to_have_value('Replace plumbing pipe and check for leaks.')
        expect(page.get_by_label('Product',exact=True)).to_have_value('7')
        expect(page.get_by_label('Unit / MOU',exact=True)).to_have_value('2')
        expect(page.get_by_label('No. of coats',exact=True)).to_have_value('3')
        expect(page.get_by_label('Assignment rate',exact=True)).to_have_value('150')
        print(f'{width}px: paired dropdowns, full-width description and saved inputs passed',flush=True)
    assert not errors, errors
    browser.close()
