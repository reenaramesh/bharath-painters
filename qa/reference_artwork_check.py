"""Known, unknown and failed-image service artwork; no application APIs."""
from playwright.sync_api import sync_playwright, expect

with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_page()
    page.route('**/artwork-audit', lambda route: route.fulfill(content_type='text/html', body='<div id="check"></div>'))
    page.route('**/service-art/plumbing.webp', lambda route: route.abort())
    page.goto('http://127.0.0.1:5173/artwork-audit')
    page.evaluate('''async()=>{
      const Refresh=await import('/@react-refresh');Refresh.default.injectIntoGlobalHook(window);
      window.$RefreshReg$=()=>{};window.$RefreshSig$=()=>type=>type;window.__vite_plugin_react_preamble_installed__=true;
      const {mountLiveScreen}=await import('/src/preview/applicationUi/liveScreensAudit.mjs');
      await mountLiveScreen('ContractorDashboard','CONTRACTOR','/dashboard','en','default');
    }''')
    expect(page.locator('img.contractor-service-art').first).to_have_attribute('src', '/service-art/painting.webp')
    expect(page.locator('[data-missing-service-art="plumbing"] svg')).to_be_visible()
    page.set_viewport_size({'width': 390, 'height': 844})
    assert page.locator('[data-missing-service-art="plumbing"]').bounding_box()['width'] == page.locator('img.contractor-service-art').first.bounding_box()['width'], 'Fallback must retain mobile illustration proportions'
    assert page.locator('img[src*="gardening"]').count() == 0
    browser.close()
print('PASS artwork: correct family, neutral unknown-service fallback and failed-image fallback')
