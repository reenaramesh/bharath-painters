"""Populated measurement screen with the shared reference theme and isolated APIs."""
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

OUT = Path(__file__).parent / 'reference-theme' / 'measurements'
OUT.mkdir(parents=True, exist_ok=True)
with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_page()
    errors = []
    page.on('pageerror', lambda e: errors.append(str(e)))
    page.route('**/reference-measurement-audit', lambda route: route.fulfill(content_type='text/html', body='<html><body><div id="check"></div></body></html>'))
    for width in (360, 390, 430, 768, 1440):
        page.set_viewport_size({'width': width, 'height': 1000})
        page.goto('http://127.0.0.1:5173/reference-measurement-audit')
        page.evaluate('''async()=>{
          const Refresh=await import('/@react-refresh');Refresh.default.injectIntoGlobalHook(window);
          window.$RefreshReg$=()=>{};window.$RefreshSig$=()=>type=>type;window.__vite_plugin_react_preamble_installed__=true;
          await import('/src/styles/application-ui.css');
          await import('/src/styles/reference-theme.css');
          const {mountPaintingAudit}=await import('/src/preview/paintingItemAudit.mjs');mountPaintingAudit(true);
          document.body.classList.add('bp-ui');
          const {default:api}=await import('/src/api/client.js');
          window.__submits=[];window.__failSubmit=true;
          api.post=async path=>{
            if(!path.endsWith('/measurement-records/7/submit/'))throw Error('Fixture blocks writes');
            window.__submits.push(path);
            if(window.__failSubmit)throw {response:{data:{detail:'Submission failed. Try again.'}}};
            return {data:{id:7,version:2,reference_no:'AREA-QA',submitted_at:'2026-10-16T10:00:00Z'}};
          };
        }''')
        root = page.locator('.bp-measurement-calculator')
        expect(root.get_by_role('heading', name='Measurements', exact=True)).to_be_visible()
        expect(root.get_by_role('button', name='Submit', exact=True)).to_be_enabled()
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
        page.screenshot(path=str(OUT / f'overview-{width}.png'), full_page=True)
        actions = root.locator('.measurement-area-actions:visible').first
        actions.locator('summary').click()
        actions.get_by_role('button', name='Edit', exact=True).click()
        expect(root.locator('.measurement-header h1')).to_have_text('Bedroom 1')
        assert root.locator('h1:visible').count() == 1
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
        page.screenshot(path=str(OUT / f'room-{width}.png'), full_page=True)
        root.get_by_role('button', name='All rooms', exact=True).click()
        submit = root.get_by_role('button', name='Submit', exact=True)
        submit.click()
        expect(page.get_by_text('Submission failed. Try again.', exact=True)).to_be_visible()
        expect(submit).to_be_enabled()
        page.evaluate('window.__failSubmit=false')
        submit.click()
        expect(root.get_by_role('button', name='Submitted', exact=True)).to_be_disabled()
        assert page.evaluate('window.__submits.length') == 2
        print(width, 'populated measurements: room navigation, error/retry, submission and overflow pass', flush=True)
    assert not errors, errors
    browser.close()
