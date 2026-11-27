from pathlib import Path
import sys
from playwright.sync_api import sync_playwright

out = Path(__file__).parent / 'painting-items'
out.mkdir(exist_ok=True)
with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_page()
    errors = []
    page.on('pageerror', lambda error: (errors.append(str(error)),print(str(error),flush=True)))
    page.set_default_timeout(8000)
    page.route('**/painting-audit', lambda route: route.fulfill(content_type='text/html', body='<html><body><div id="check"></div></body></html>'))
    def mount(calculator=False):
        page.goto('http://127.0.0.1:5173/painting-audit')
        page.evaluate('''async calculator => {
          const Refresh = await import('/@react-refresh'); Refresh.default.injectIntoGlobalHook(window);
          window.$RefreshReg$ = () => {}; window.$RefreshSig$ = () => type => type; window.__vite_plugin_react_preamble_installed__ = true;
          const {mountPaintingAudit} = await import('/src/preview/paintingItemAudit.mjs'); mountPaintingAudit(calculator);
        }''', calculator)
    for width in ([int(value) for value in sys.argv[1:] if value.isdigit()] or [360,390,430,490,768,1440]):
        page.set_viewport_size({'width':width, 'height':900})
        mount()
        page.get_by_role('button', name='Add Painting Item', exact=True).click()
        page.get_by_role('checkbox', name='Select surface Walls', exact=True).check()
        page.get_by_role('button', name='Select all').click()
        page.get_by_role('combobox', name='Product', exact=True).select_option('1')
        assert page.get_by_label('Painting Process',exact=True).count() == 0
        page.locator('.gq-painting-specs').scroll_into_view_if_needed()
        page.screenshot(path=str(out/f'{width}-materials.png'))
        for row in page.locator('.gq-process-row').all():
            boxes=[item.bounding_box() for item in row.locator(':scope > *').all()]
            assert max(box['y'] for box in boxes)-min(box['y'] for box in boxes)<2
        page.get_by_role('spinbutton', name='Rate', exact=True).fill('20')
        page.get_by_role('checkbox',name='Select surface Ceiling',exact=True).check()
        page.get_by_role('button',name='Select all').click()
        assert page.get_by_role('textbox',name='Total Area',exact=True).input_value()=='450'
        page.get_by_role('checkbox',name='Select surface Ceiling',exact=True).uncheck()
        page.get_by_role('button',name='Select all').click()
        assert page.get_by_role('textbox', name='Total Area', exact=True).input_value() == '330'
        assert page.get_by_role('dialog').get_by_text('Amount: INR 6,600').is_visible()
        page.get_by_role('dialog').locator('.gq-dialog-body').evaluate('(e)=>e.scrollTop=0')
        page.locator('.gq-surface-carousel-track').evaluate_all('(tracks)=>tracks.forEach(e=>e.scrollLeft=0)')
        page.screenshot(path=str(out/f'{width}-add-popup.png'))
        page.get_by_role('dialog').locator('.gq-dialog-body').evaluate('(e)=>e.scrollTop=e.scrollHeight')
        page.screenshot(path=str(out/f'{width}-popup-pricing.png'))
        page.get_by_role('button', name='Add to Quotation', exact=True).click()
        page.wait_for_function('window.__paintingState.groups.length===1')
        assert page.evaluate('window.__paintingState.rates[window.__paintingState.groups[0].id]') == '20'
        page.get_by_role('button', name='Add Painting Item', exact=True).click()
        page.get_by_role('checkbox', name='Select surface Walls', exact=True).check()
        assert page.get_by_role('checkbox', name='Select Bedroom 1').is_disabled()
        assert page.get_by_text('Already Assigned', exact=True).is_visible()
        page.get_by_role('radio',name='Exterior',exact=True).check()
        page.get_by_role('checkbox', name='Select surface Walls', exact=True).check()
        page.get_by_role('button', name='Select all').click()
        assert page.get_by_role('textbox', name='Total Area', exact=True).input_value() == '40'
        page.get_by_role('combobox', name='Product', exact=True).select_option('3')
        page.get_by_role('spinbutton', name='Rate', exact=True).fill('30')
        page.get_by_role('button', name='Add to Quotation', exact=True).click()
        page.wait_for_function('window.__paintingState.groups.length===2')
        page.get_by_role('button',name=__import__('re').compile('^Actions for ')).first.click()
        page.get_by_role('menuitem',name='Edit',exact=True).click()
        assert page.get_by_role('checkbox', name='Select Bedroom 1').is_checked()
        assert page.get_by_role('checkbox', name='Select Bedroom 1').is_enabled()
        page.get_by_role('checkbox',name='Select surface Ceiling',exact=True).check()
        page.get_by_role('button',name='Select all').click()
        page.get_by_role('spinbutton', name='Rate', exact=True).fill('25')
        page.get_by_role('button', name='Save Changes', exact=True).click()
        assert page.evaluate('window.__paintingState.groups.length') == 2
        assert page.evaluate('window.__paintingState.groups[0].surfaces') == ['WALL','CEILING']
        page.get_by_role('button',name=__import__('re').compile('^Actions for ')).first.click()
        page.get_by_role('menuitem',name='Edit',exact=True).click()
        assert page.get_by_role('checkbox',name='Select surface Walls',exact=True).is_checked()
        assert page.get_by_role('checkbox',name='Select surface Ceiling',exact=True).is_checked()
        assert page.get_by_role('textbox',name='Total Area',exact=True).input_value()=='450'
        page.get_by_role('button',name='Save Changes',exact=True).click()
        if not page.evaluate('document.documentElement.scrollWidth<=innerWidth'):
            page.screenshot(path=str(out/f'{width}-overflow.png'),full_page=True)
            print(page.evaluate('Array.from(document.querySelectorAll("*")).filter(e=>e.getBoundingClientRect().right>innerWidth+1).map(e=>[e.tagName,e.className,e.getBoundingClientRect().width]).slice(0,20)'),flush=True)
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
        page.screenshot(path=str(out/f'{width}-items.png'),full_page=True)
        page.once('dialog', lambda dialog: dialog.accept())
        page.get_by_role('button',name=__import__('re').compile('^Actions for ')).first.click()
        page.get_by_role('menuitem',name='Delete',exact=True).click()
        page.wait_for_function('window.__paintingState.groups.length===1')
        if '--popup-only' in sys.argv:
            print(f'{width}px: painting carousel, multiple surfaces, saved selection, area separation and no page overflow passed',flush=True)
            continue
        mount(calculator=True)
        page.get_by_role('combobox', name='Painting Area', exact=True).wait_for()
        assert page.get_by_text('Overall saved net area: 600 sqft', exact=True).is_visible()
        page.get_by_role('combobox', name='Painting Area', exact=True).select_option('EXTERIOR')
        if not page.evaluate('document.documentElement.scrollWidth<=innerWidth'):
            page.screenshot(path=str(out/f'{width}-overflow.png'),full_page=True)
            print(page.evaluate('Array.from(document.querySelectorAll("*")).filter(e=>e.getBoundingClientRect().right>innerWidth+1).map(e=>[e.tagName,e.className,e.getBoundingClientRect().width]).slice(0,20)'),flush=True)
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
        page.screenshot(path=str(out/f'{width}-calculator.png'),full_page=True)
        page.goto('http://127.0.0.1:5173/painting-audit')
        page.evaluate('''async () => {
          const Refresh = await import('/@react-refresh'); Refresh.default.injectIntoGlobalHook(window);
          window.$RefreshReg$ = () => {}; window.$RefreshSig$ = () => type => type; window.__vite_plugin_react_preamble_installed__ = true;
          const {mountAudit} = await import('/src/preview/quotationAudit.mjs'); await mountAudit('QuotationBuilder',{measured:true});
        }''')
        page.get_by_role('button',name='Continue',exact=True).click()
        page.get_by_role('button',name='Add Painting Item',exact=True).wait_for()
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
        page.screenshot(path=str(out/f'{width}-builder-step2.png'),full_page=True)
        page.get_by_role('button',name='Continue',exact=True).click()
        page.get_by_role('button',name='Preview quotation',exact=True).wait_for()
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
        page.screenshot(path=str(out/f'{width}-builder-step3.png'),full_page=True)
        print(f'{width}px: add/edit, area separation, assigned selection, deletion, calculator totals and overflow passed', flush=True)
    assert not errors, errors
    browser.close()
