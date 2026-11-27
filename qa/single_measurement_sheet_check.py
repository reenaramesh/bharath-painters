from pathlib import Path
from playwright.sync_api import sync_playwright, expect

out = Path(__file__).parent / 'single-measurement-sheet'
out.mkdir(exist_ok=True)
with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_page()
    errors = []
    page.on('pageerror', lambda error: errors.append(str(error)))
    page.route('**/single-sheet-audit', lambda route: route.fulfill(content_type='text/html', body='<html><body><div id="check"></div></body></html>'))
    def mount(quotation=False):
        page.goto('http://127.0.0.1:5173/single-sheet-audit')
        page.evaluate('''async quotation => {
          const Refresh = await import('/@react-refresh'); Refresh.default.injectIntoGlobalHook(window);
          window.$RefreshReg$ = () => {}; window.$RefreshSig$ = () => type => type; window.__vite_plugin_react_preamble_installed__ = true;
          if (quotation) {
            const {measurement} = await import('/src/preview/quotationGrouping/fixtures.js');
            measurement.rooms[0].name = 'Basement';
            measurement.surfaces.push({id:9991,room:measurement.rooms[0].id,work_area:'INTERIOR',surface_type:'CEILING',net_area:120,gross_area:120}, {id:9992,room:measurement.rooms[0].id,work_area:'INTERIOR',surface_type:'DOOR',net_area:20,gross_area:20});
            const {mountAudit} = await import('/src/preview/quotationAudit.mjs'); await mountAudit('QuotationBuilder',{measured:true});
          } else {
            const {mountPaintingAudit,measured} = await import('/src/preview/paintingItemAudit.mjs');
            measured.rooms[0].name = 'Basement'; measured.rooms[0].painting_area='INTERIOR'; mountPaintingAudit(true);
          }
        }''', quotation)
    for width in [360,390,430,768,1440]:
        page.set_viewport_size({'width':width,'height':1000})
        mount()
        expect(page.get_by_role('heading',name='Measurements',exact=True)).to_be_visible()
        assert page.locator('.measurement-category-total').count()==3
        expect(page.locator('.measurement-category-total').filter(has=page.get_by_text('Walls',exact=True))).to_contain_text('370 sqft')
        if width < 768:
            page.get_by_role('button',name='Summary',exact=True).click()
        expect(page.get_by_role('region',name='Measurements for all rooms and surfaces').filter(visible=True)).to_contain_text('Basement')
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
        page.screenshot(path=str(out/f'{width}-all-rooms.png'),full_page=True)
        if width < 768:
            page.get_by_role('button',name='Rooms',exact=True).click()
            page.get_by_role('button',name='Basement').click()
            page.get_by_role('button',name='Edit measurements',exact=True).click()
        else:
            page.get_by_role('button',name='Basement').click()
            page.get_by_role('button',name='Edit Measurements',exact=True).click()
        expect(page.get_by_text('Normal Walls',exact=True).filter(visible=True)).to_be_visible()
        expect(page.get_by_text('Exterior Walls',exact=True).filter(visible=True)).to_be_visible()
        expect(page.get_by_text('Ceiling',exact=True).filter(visible=True).first).to_be_visible()
        page.get_by_role('combobox',name='Painting Area',exact=True).select_option('EXTERIOR')
        expect(page.get_by_text('Normal Walls',exact=True).filter(visible=True)).to_be_visible()
        expect(page.get_by_text('Ceiling',exact=True).filter(visible=True).first).to_be_visible()
        page.screenshot(path=str(out/f'{width}-room-all-surfaces.png'),full_page=True)
        mount(True)
        expect(page.get_by_role('heading',name='Property measurements',exact=True)).to_be_visible()
        assert page.locator('.gq-measurement-table-card').count()==1
        expect(page.locator('.gq-measurement-table-card')).to_contain_text('Basement')
        expect(page.locator('.gq-measurement-table-card')).to_contain_text('Net Ceiling')
        expect(page.locator('.gq-measurement-table-card')).to_contain_text('Door')
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
        page.screenshot(path=str(out/f'{width}-quotation-single-sheet.png'),full_page=True)
        print(f'{width}px: combined property sheet, basement ceiling, mixed room surfaces and no overflow passed',flush=True)
    assert not errors, errors
    browser.close()
