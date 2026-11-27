from pathlib import Path
from playwright.sync_api import sync_playwright, expect

out = Path(__file__).parent / 'painting-room-cards'
out.mkdir(exist_ok=True)
with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_page()
    page.set_default_timeout(8000)
    errors = []
    page.on('pageerror', lambda error: errors.append(str(error)))
    page.route('**/room-cards-audit', lambda route: route.fulfill(content_type='text/html', body='<html><body><div id="check"></div></body></html>'))
    for width in [360,390,430,768,1440]:
        page.set_viewport_size({'width':width,'height':900})
        page.goto('http://127.0.0.1:5173/room-cards-audit')
        page.evaluate('''async () => {
          const Refresh = await import('/@react-refresh'); Refresh.default.injectIntoGlobalHook(window);
          window.$RefreshReg$ = () => {}; window.$RefreshSig$ = () => type => type; window.__vite_plugin_react_preamble_installed__ = true;
          const {mountPaintingAudit,measured} = await import('/src/preview/paintingItemAudit.mjs');
          ['Master Bedroom','Kitchen','Living / Dining Room','Basement Common Area','Balcony','Guest Bedroom With Attached Dressing Area'].forEach((name,index) => {
            const id=index+2;
            measured.rooms.push({id,name,measurement_record:7});
            measured.surfaces.push({id:100+id,room:id,work_area:'INTERIOR',surface_type:'WALL',name:name+' walls',net_area:100+index*10,measurement_record:7});
          });
          mountPaintingAudit();
        }''')
        page.get_by_role('button',name='Add Painting Item',exact=True).click()
        page.get_by_role('checkbox',name='Select surface Walls',exact=True).check()
        page.wait_for_function("getComputedStyle(document.querySelector('.gq-room-list')).display === 'grid'")
        page.evaluate('() => document.fonts.ready.then(() => true)')
        cards = page.locator('.gq-room-option').evaluate_all('''cards => cards.map(card=>({
          box:card.getBoundingClientRect().toJSON(),
          name:card.querySelector('span').getBoundingClientRect().toJSON(),
          area:card.querySelector('b').getBoundingClientRect().toJSON(),
          font:Number.parseFloat(getComputedStyle(card.querySelector('span')).fontSize),
          overflow:card.scrollWidth>card.clientWidth
        }))''')
        assert len(cards) == 7
        assert abs(cards[0]['box']['y']-cards[1]['box']['y']) < 2
        assert cards[0]['box']['x']+cards[0]['box']['width'] <= cards[1]['box']['x']
        assert abs(cards[0]['box']['y']-cards[2]['box']['y']) < 2
        assert cards[1]['box']['x']+cards[1]['box']['width'] <= cards[2]['box']['x']
        assert cards[3]['box']['y'] > cards[0]['box']['y']
        for card in cards:
            assert card['area']['y'] >= card['name']['y']+card['name']['height']-1
            assert card['font'] <= 13
            assert not card['overflow']
        page.get_by_role('checkbox',name='Select Master Bedroom',exact=True).check()
        page.get_by_role('checkbox',name='Select Kitchen',exact=True).check()
        expect(page.get_by_role('textbox',name='Total Area',exact=True)).to_have_value('210')
        page.get_by_role('button',name='Select all',exact=True).click()
        expect(page.get_by_role('textbox',name='Total Area',exact=True)).to_have_value('1,080')
        page.locator('.gq-room-list').evaluate("e=>e.scrollIntoView({block:'start',behavior:'instant'})")
        page.screenshot(path=str(out/f'{width}-rooms.png'))
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        page.get_by_role('combobox',name='Product',exact=True).select_option('1')
        page.get_by_role('spinbutton',name='Rate',exact=True).fill('20')
        page.get_by_role('button',name='Add to Quotation',exact=True).click()
        expect(page.get_by_role('dialog')).to_have_count(0)
        page.get_by_role('button',name='Add Painting Item',exact=True).click()
        page.get_by_role('checkbox',name='Select surface Walls',exact=True).check()
        expect(page.get_by_role('checkbox',name='Select Master Bedroom',exact=True)).to_be_disabled()
        print(f'{width}px: three room cards per row, sqft below name, long names, selection totals and assigned state passed',flush=True)
    assert not errors, errors
    browser.close()
