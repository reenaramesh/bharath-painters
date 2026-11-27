from pathlib import Path
from playwright.sync_api import sync_playwright

out = Path(__file__).parent / 'measurement-card-menu'
out.mkdir(exist_ok=True)

with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_page()
    errors = []
    page.on('pageerror', lambda error: errors.append(str(error)))
    page.route('**/measurement-menu-audit', lambda route: route.fulfill(
        content_type='text/html', body='<html><body><div id="check"></div></body></html>'))

    def mount(width, classification='INTERIOR'):
        page.set_viewport_size({'width': width, 'height': 1000})
        page.goto('http://127.0.0.1:5173/measurement-menu-audit')
        page.evaluate('''async classification => {
            const Refresh = await import('/@react-refresh');
            Refresh.default.injectIntoGlobalHook(window);
            window.$RefreshReg$ = () => {};
            window.$RefreshSig$ = () => type => type;
            window.__vite_plugin_react_preamble_installed__ = true;
            await import('/src/styles/application-ui.css');
            document.body.classList.add('bp-ui');
            const audit = await import('/src/preview/paintingItemAudit.mjs');
            const m = audit.measured;
            m.rooms[0].painting_area = classification;
            ['Balcony', 'Hall', 'Kitchen'].forEach((name, index) => {
                const id = index + 2;
                m.rooms.push({id, name, measurement_record: 7});
                m.surfaces.push({...m.surfaces[0], id: 100 + id, room: id});
            });
            audit.mountPaintingAudit(true);
            window.__surfaceWrites = [];
            const {default: api} = await import('/src/api/client.js');
            api.post = async (path, payload) => {
                if (!path.endsWith('/measurements/')) throw Error('Fixture blocks other writes');
                window.__surfaceWrites.push(payload);
                return {data: {...payload, id: 999, measurement_record: 7}};
            };
        }''', classification)
        page.locator('.bp-measurement-calculator h1').first.wait_for()
        page.wait_for_load_state('networkidle')

    for width in [360, 390, 430, 490, 768, 1024, 1440]:
        mount(width)
        trigger = page.locator('.measurement-area-actions > summary:visible').first
        assert trigger.bounding_box()['width'] >= 44
        trigger.click()
        menu = page.locator('.measurement-area-action-list:visible')
        assert menu.get_by_role('button', name='View', exact=True).is_visible()
        assert menu.get_by_role('button', name='Edit', exact=True).is_visible()
        assert menu.get_by_role('button', name='Delete', exact=True).is_visible()
        assert page.locator('button[aria-label^="Delete "]:visible').count() == 0
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        box = menu.bounding_box()
        assert box['x'] >= 0 and box['x'] + box['width'] <= width
        page.screenshot(path=str(out / f'{width}-menu.png'), full_page=True)
        page.keyboard.press('Escape')
        assert page.locator('.measurement-area-actions[open]').count() == 0
        assert trigger.evaluate('node => node === document.activeElement')
        trigger.press('Enter')
        menu.get_by_role('button', name='View', exact=True).click()
        assert page.locator('[role="dialog"]').is_visible()
        mount(width)
        page.locator('.measurement-area-actions > summary:visible').first.click()
        page.locator('.measurement-area-action-list:visible').get_by_role('button', name='Edit', exact=True).click()
        page.get_by_role('button', name='Change Room', exact=True).wait_for()
        assert page.get_by_text('Painting area for new surfaces', exact=True).count() == 0
        if width >= 768:
            page.get_by_role('combobox', name='Search surface').click()
            options = page.locator('.measurement-surface-options > button')
            boxes = options.evaluate_all('nodes => nodes.slice(0, 2).map(node => node.getBoundingClientRect().toJSON())')
            assert boxes[1]['y'] - boxes[0]['y'] - boxes[0]['height'] >= 7
            page.screenshot(path=str(out / f'{width}-surfaces.png'), full_page=True)
            options.get_by_text('Wall', exact=True).click()
        else:
            page.get_by_role('button', name='Add Wall', exact=True).click()
        page.get_by_role('spinbutton', name='Length in ft', exact=True).fill('10')
        page.get_by_role('spinbutton', name='Width or height in ft', exact=True).fill('5')
        page.get_by_role('button', name='Save Wall', exact=True).click()
        page.wait_for_function('window.__surfaceWrites.length === 1')
        assert page.evaluate('window.__surfaceWrites[0].work_area') == 'INTERIOR'
        mount(width, 'EXTERIOR')
        page.locator('.measurement-area-actions > summary:visible').first.click()
        page.locator('.measurement-area-action-list:visible').get_by_role('button', name='Edit', exact=True).click()
        page.get_by_role('button', name='Change Room', exact=True).wait_for()
        if width >= 768:
            page.get_by_role('combobox', name='Search surface').click()
            page.locator('.measurement-surface-options > button').get_by_text('Wall', exact=True).click()
        else:
            page.get_by_role('button', name='Add Wall', exact=True).click()
        page.get_by_role('spinbutton', name='Length in ft', exact=True).fill('10')
        page.get_by_role('spinbutton', name='Width or height in ft', exact=True).fill('5')
        page.get_by_role('button', name='Save Wall', exact=True).click()
        page.wait_for_function('window.__surfaceWrites.length === 1')
        assert page.evaluate('window.__surfaceWrites[0].work_area') == 'EXTERIOR'
        mount(width)
        confirmations = []
        def cancel(dialog):
            confirmations.append(dialog.message)
            dialog.dismiss()
        page.once('dialog', cancel)
        page.locator('.measurement-area-actions > summary:visible').first.click()
        page.locator('.measurement-area-action-list:visible').get_by_role('button', name='Delete', exact=True).click()
        assert confirmations and 'every surface' in confirmations[0]
        if width >= 1024:
            assert len(page.locator('.measurement-area-cards').evaluate('node => getComputedStyle(node).gridTemplateColumns.split(" ")')) == 4
        print(f'{width}: menu, keyboard, View, Edit, cancelled Delete and layout passed')
    assert not errors, errors
    browser.close()
