from pathlib import Path
import sys
from playwright.sync_api import sync_playwright
sys.stdout.reconfigure(encoding='utf-8')

OUT=Path(__file__).parent/'application-ui-live'
OUT.mkdir(exist_ok=True)
SCREENS=[
 ('ContractorDashboard','CONTRACTOR','/dashboard'),
 ('Customers','CONTRACTOR','/customers'),
 ('Properties','CONTRACTOR','/properties'),
 ('CustomerDetail','CONTRACTOR','/customers/999991'),
 ('Tasks','CONTRACTOR','/tasks'),
 ('ContractorNetwork','CONTRACTOR','/contractor-network'),
 ('Invoices','CONTRACTOR','/invoices'),
 ('MasterServices','CONTRACTOR','/master-services'),
 ('Settings','CONTRACTOR','/settings'),
 ('CustomerDashboard','CUSTOMER','/customer-dashboard'),
 ('Dashboard','PAINTER','/dashboard'),
 ('AdminDashboard','ADMIN','/dashboard'),
 ('SupportWorkspace','SUPPORT','/support-workspace'),
 ('Login','CONTRACTOR','/login'),
 ('Register','CONTRACTOR','/register'),
 ('ForgotPassword','CONTRACTOR','/forgot-password'),
]
with sync_playwright() as p:
    browser=p.chromium.launch()
    page=browser.new_page()
    page.set_default_timeout(10000)
    errors=[]
    page.on('pageerror',lambda error:errors.append(str(error)))
    page.route('**/application-live-audit',lambda route:route.fulfill(content_type='text/html',body='<html><body><div id="check"></div></body></html>'))
    for width in (list(map(int,sys.argv[1:])) or [360,390,430,490,768,1024,1440]):
        page.set_viewport_size({'width':width,'height':1000})
        page.goto('http://127.0.0.1:5173/application-live-audit')
        page.evaluate('''async()=>{
          const Refresh=await import('/@react-refresh');Refresh.default.injectIntoGlobalHook(window);
          window.$RefreshReg$=()=>{};window.$RefreshSig$=()=>type=>type;window.__vite_plugin_react_preamble_installed__=true;
          window.audit=await import('/src/preview/applicationUi/liveScreensAudit.mjs');
        }''')
        for name,role,route in SCREENS:
            before=len(errors)
            page.evaluate('args=>window.audit.mountLiveScreen(...args)',[name,role,route])
            try:
                page.locator('h1:visible,h2:visible').first.wait_for()
            except Exception:
                print({'width':width,'screen':name,'errors':errors,'body':page.locator('body').inner_text()[:1600]},flush=True)
                raise
            page.wait_for_timeout(150)
            assert len(errors)==before,(width,name,errors[before:])
            assert page.evaluate('document.documentElement.scrollWidth<=innerWidth'),(width,name,'page overflow')
            assert page.locator('.bp-ui-page-title:visible,.bp-ui-section-heading:visible,.bp-page-header h1:visible').count()>0,(width,name,'missing shared heading')
            if name not in ['Login','Register','ForgotPassword']:
                assert page.locator('.minimia-shell').evaluate('(e)=>getComputedStyle(e).getPropertyValue("--bp-brand").trim()')=='#245b75',(name,'user theme not applied')
            outside=page.evaluate('''()=>[...document.querySelectorAll('main button,main input,main select,main textarea')].filter(e=>e.getClientRects().length&&!e.closest('table')).filter(e=>{const r=e.getBoundingClientRect();if(r.left>=-1&&r.right<=innerWidth+1)return false;for(let p=e.parentElement;p&&p.tagName!=='BODY';p=p.parentElement){if(['auto','scroll'].includes(getComputedStyle(p).overflowX)&&p.scrollWidth>p.clientWidth)return false;}return true;}).map(e=>({tag:e.tagName,label:e.getAttribute('aria-label'),className:e.className}))''')
            assert not outside,(width,name,'controls outside viewport',outside)
            if page.locator('.bp-topbar-search').is_visible():
                search=page.locator('.bp-topbar-search').bounding_box()
                language=page.locator('.bp-topbar select:visible').first.bounding_box()
                if language:
                    assert search['x']+search['width']<=language['x']+1,(width,name,'topbar search overlap')
            page.screenshot(path=str(OUT/f'{width}-{name}.png'),full_page=True)
        print(f'{width}px: {len(SCREENS)} actual screens render with shared UI, no page overflow or runtime errors',flush=True)
    # Long translated copy in actual shell and controls.
    for language in ['kn','te']:
        page.set_viewport_size({'width':390,'height':1000})
        page.evaluate('args=>window.audit.mountLiveScreen(...args)',['Customers','CONTRACTOR','/customers',language])
        page.locator('h1').first.wait_for()
        page.screenshot(path=str(OUT/f'390-Customers-{language}.png'),full_page=True)
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
    assert not errors,errors
    browser.close()
