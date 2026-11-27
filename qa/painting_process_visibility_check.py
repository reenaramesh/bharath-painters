from pathlib import Path
from playwright.sync_api import sync_playwright, expect

out = Path(__file__).parent / 'painting-process-visibility'
out.mkdir(exist_ok=True)
with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_page()
    page.set_default_timeout(8000)
    errors = []
    page.on('pageerror', lambda error: errors.append(str(error)))
    page.route('**/process-visibility-audit', lambda route: route.fulfill(content_type='text/html', body='<html><body><div id="check"></div></body></html>'))
    for width in [360,390,430,768,1440]:
        page.set_viewport_size({'width':width,'height':900})
        page.goto('http://127.0.0.1:5173/process-visibility-audit')
        page.evaluate('''async () => {
          const Refresh = await import('/@react-refresh'); Refresh.default.injectIntoGlobalHook(window);
          window.$RefreshReg$ = () => {}; window.$RefreshSig$ = () => type => type; window.__vite_plugin_react_preamble_installed__ = true;
          const {mountPaintingAudit} = await import('/src/preview/paintingItemAudit.mjs'); mountPaintingAudit();
        }''')
        page.get_by_role('button',name='Add Painting Item',exact=True).click()
        expect(page.get_by_role('combobox',name='Painting Process',exact=True)).to_have_count(0)
        expect(page.get_by_role('group',name='Primer',exact=True)).to_have_count(0)
        expect(page.get_by_role('group',name='Putty',exact=True)).to_have_count(0)
        for name in ['Brand','Product','Coats']:
            expect(page.get_by_role('combobox',name=name,exact=True)).to_have_count(1)
        assert page.locator('.gq-process-column-headings > span').all_text_contents() == ['Brand','Product','Coats']
        page.get_by_role('combobox',name='Brand',exact=True).select_option('1')
        page.get_by_role('combobox',name='Product',exact=True).select_option('2')
        page.get_by_role('combobox',name='Coats',exact=True).select_option('3')
        description = 'Prepare the surface, apply primer and finish coats as agreed.'
        page.get_by_label('Description',exact=True).fill(description)
        page.locator('.gq-painting-specs').scroll_into_view_if_needed()
        page.screenshot(path=str(out/f'{width}-single-material-row.png'))
        page.get_by_role('checkbox',name='Select surface Walls',exact=True).check()
        page.get_by_role('button',name='Select all',exact=True).click()
        page.get_by_role('spinbutton',name='Rate',exact=True).fill('20')
        boxes = page.get_by_role('textbox',name='Total Area',exact=True).evaluate("area => ({area:area.getBoundingClientRect().toJSON(),rate:document.querySelector('input[aria-label=\"Rate\"]').getBoundingClientRect().toJSON()})")
        assert abs(boxes['area']['y'] - boxes['rate']['y']) < 2
        assert boxes['area']['x'] + boxes['area']['width'] <= boxes['rate']['x']
        page.locator('.gq-painting-pricing-row').scroll_into_view_if_needed()
        page.screenshot(path=str(out/f'{width}-single-rate.png'))
        page.get_by_role('button',name='Add to Quotation',exact=True).click()
        expect(page.get_by_role('dialog')).to_have_count(0)
        state = page.evaluate('window.__paintingState')
        assert state['groups'][0]['spec']['description'] == description
        assert state['groups'][0]['spec']['coats'] == 3
        assert float(state['rates'][state['groups'][0]['id']]) == 20
        assert state['groups'][0]['spec'].get('painting_process') is None
        page.get_by_role('button',name=__import__('re').compile('^Actions for ')).first.click()
        page.get_by_role('menuitem',name='Edit',exact=True).click()
        expect(page.get_by_label('Description',exact=True)).to_have_value(description)
        expect(page.get_by_role('combobox',name='Product',exact=True)).to_have_value('2')
        expect(page.get_by_role('combobox',name='Coats',exact=True)).to_have_value('3')
        expect(page.get_by_role('spinbutton',name='Rate',exact=True)).to_have_value('20')
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        print(f'{width}px: one material row, written process, paired pricing and saved edit passed',flush=True)
    assert not errors, errors
    browser.close()
