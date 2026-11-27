from pathlib import Path
from playwright.sync_api import sync_playwright

out = Path(__file__).parent / 'measurement-layout'
out.mkdir(exist_ok=True)

with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_page()
    page.set_default_timeout(9000)
    errors = []
    page.on('pageerror', lambda error: errors.append(str(error)))
    page.route('**/measurement-layout-audit', lambda route: route.fulfill(
        content_type='text/html', body='<html><body><div id="check"></div></body></html>'))

    def mount(empty=False):
        page.goto('http://127.0.0.1:5173/measurement-layout-audit')
        page.evaluate('''async empty => {
            const Refresh = await import('/@react-refresh');
            Refresh.default.injectIntoGlobalHook(window);
            window.$RefreshReg$ = () => {};
            window.$RefreshSig$ = () => type => type;
            window.__vite_plugin_react_preamble_installed__ = true;
            await import('/src/styles/application-ui.css');
            const {mountPaintingAudit} = await import('/src/preview/paintingItemAudit.mjs');
            const {default: api} = await import('/src/api/client.js');
            mountPaintingAudit(true);
            const get = api.get;
            api.get = async (...args) => empty && args[0].endsWith('/measurements/')
                ? {data: []} : get(...args);
            window.__submitCalls = [];
            api.post = async path => {
                if (!path.endsWith('/submit/')) throw Error('Fixture blocks live writes');
                window.__submitCalls.push(path);
                await new Promise(resolve => setTimeout(resolve, 150));
                if (window.__submitFail) throw {response: {data: {detail: 'Submission failed. Try again.'}}};
                return {data: {id: 7, version: 2, reference_no: 'AREA-QA', submitted_at: '2026-10-13T10:00:00Z'}};
            };
        }''', empty)
        page.locator('.bp-measurement-calculator h1').first.wait_for(state='attached')
        page.locator('.minimia-shell').evaluate("node => node.classList.add('bp-ui')")

    def no_overflow():
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'), 'Page overflows horizontally'

    page.set_viewport_size({'width': 1440, 'height': 1000})
    mount()
    page.get_by_role('button', name='Bedroom 1', exact=False).click()
    page.get_by_role('button', name='Edit Measurements', exact=True).click()
    page.screenshot(path=str(out / 'desktop-room-check.png'), full_page=True)
    assert page.locator('.bp-measurement-calculator h1:visible').count() == 1, 'Duplicate responsive room headers are visible'

    for width in [1440, 360, 390, 430, 768, 1920]:
        page.set_viewport_size({'width': width, 'height': 1000})
        mount()
        root = page.locator('.bp-measurement-calculator')
        page.screenshot(path=str(out / f'{width}-overview.png'), full_page=True)
        assert root.locator('h1:visible').count() == 1, 'Duplicate responsive headers are visible'
        header = root.locator('.measurement-header')
        assert header.count() == 1
        assert header.get_by_role('heading', name='Measurements', exact=True).count() == 1
        submit = header.get_by_role('button', name='Submit to customer', exact=True)
        assert submit.is_enabled()
        assert submit.locator('svg').count() == 1
        assert abs(submit.bounding_box()['x'] - header.locator('.measurement-actions').bounding_box()['x']) < 2
        assert 'Private draft.' not in root.inner_text()
        assert 'Editing will make' not in root.inner_text()
        assert header.bounding_box()['y'] < root.get_by_role('region', name='Painting area and saved totals').bounding_box()['y']
        no_overflow()
        if width < 768:
            root.get_by_role('button', name='Bedroom 1', exact=False).click()
            root.get_by_role('button', name='Edit measurements', exact=True).click()
        else:
            root.get_by_role('button', name='Bedroom 1', exact=False).click()
            page.get_by_role('button', name='Edit Measurements', exact=True).click()
        header = root.locator('.measurement-header')
        assert root.locator('h1:visible').count() == 1
        assert header.get_by_role('heading', name='Bedroom 1', exact=True).count() == 1
        assert header.get_by_role('navigation', name='Room measurement view').count() == 1
        for label in header.locator('.measurement-tabs button span').all():
            assert label.evaluate('node => node.getBoundingClientRect().height < 25'), 'Tab label wraps'
            assert label.evaluate('node => node.getBoundingClientRect().right <= node.parentElement.getBoundingClientRect().right'), 'Tab label overflows'
        assert header.locator('.measurement-area-value').inner_text() == '600 sq.ft'
        no_overflow()
        page.screenshot(path=str(out / f'{width}-room.png'), full_page=True)
        header.get_by_role('button', name='Summary', exact=True).click()
        assert header.get_by_role('button', name='Summary', exact=True).get_attribute('aria-pressed') == 'true'
        header.get_by_role('button', name='Deduct / Add', exact=True).click()
        root.get_by_role('heading', name='Deductions / Additions', exact=True).wait_for()
        root.get_by_role('button', name='Add item', exact=True).click()
        page.get_by_role('heading', name='Add Deduction / Addition', exact=True).wait_for()
        page.get_by_role('button', name='Close dialog', exact=True).click()
        header.get_by_role('button', name='Change Room', exact=True).click()
        page.get_by_role('combobox', name='Select Section', exact=True).wait_for()
        page.get_by_role('button', name='Close dialog', exact=True).click()
        header.get_by_role('button', name='Surfaces', exact=True).click()
        if width >= 768:
            search = root.get_by_role('combobox', name='Search surface', exact=True)
            assert float(search.evaluate('node => getComputedStyle(node).paddingLeft').removesuffix('px')) >= 40
            search.fill('Wall')
            root.get_by_role('button', name='Wall', exact=True).click()
        else:
            root.get_by_role('button', name='Add Wall', exact=True).click()
        root.get_by_role('textbox', name='Surface name', exact=True).wait_for()
        root.get_by_role('spinbutton', name='Length in ft', exact=True).fill('12')
        root.get_by_role('spinbutton', name='Width or height in ft', exact=True).fill('10')
        no_overflow()
        page.screenshot(path=str(out / f'{width}-surface-editor.png'), full_page=True)
        header.get_by_role('button', name='All rooms', exact=True).click()
        submit = root.get_by_role('button', name='Submit to customer', exact=True)
        page.evaluate('window.__submitFail = true')
        submit.click()
        page.get_by_text('Submission failed. Try again.', exact=True).wait_for()
        assert submit.is_enabled()
        page.evaluate('window.__submitFail = false')
        submit.click()
        sent = root.get_by_role('button', name='Submitted to customer', exact=True)
        sent.wait_for()
        assert sent.is_disabled()
        assert page.evaluate('window.__submitCalls.length') == 2
        page.screenshot(path=str(out / f'{width}-submitted.png'), full_page=True)
        print(f'{width}px: one left-aligned header, tabs, room form, surface editor, totals, submission states and overflow passed', flush=True)

    mount(empty=True)
    assert page.get_by_role('button', name='Submit to customer', exact=True).is_disabled()
    assert not errors, errors
    browser.close()
