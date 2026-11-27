from pathlib import Path
from playwright.sync_api import sync_playwright

out = Path(__file__).parent / 'lumpsum-popup'
out.mkdir(exist_ok=True)
with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_page()
    page.set_default_timeout(8000)
    page.on('pageerror', lambda error: print(str(error), flush=True))
    page.route('**/ui-check', lambda route: route.fulfill(content_type='text/html', body='<html><body><div id="check"></div></body></html>'))
    for width in [360, 390, 430, 768, 1440]:
        page.set_viewport_size({'width': width, 'height': 900})
        page.goto('http://127.0.0.1:5173/ui-check')
        page.evaluate('''async () => {
          const Refresh = await import('/@react-refresh');
          Refresh.default.injectIntoGlobalHook(window);
          window.$RefreshReg$ = () => {};
          window.$RefreshSig$ = () => type => type;
          window.__vite_plugin_react_preamble_installed__ = true;
          await import('/src/index.css');
          const source = await (await fetch('/src/components/QuotationPricingRows.jsx')).text();
          const reactPath = source.match(/from "([^"]*\/react\.js\?v=[^"]+)"/)[1];
          const ReactModule = await import(reactPath);
          const React = ReactModule.default || ReactModule;
          const mainSource = await (await fetch('/src/main.jsx')).text();
          const rootPath = mainSource.match(/from "([^"]*react-dom_client\.js[^\"]*)"/)[1];
          const RootModule = await import(rootPath);
          const {createRoot} = RootModule.default || RootModule;
          const {default:Rows} = await import('/src/components/QuotationPricingRows.jsx');
          const {LanguageProvider} = await import('/src/i18n/LanguageContext.jsx');
          const {default:AuthContext} = await import('/src/context/auth-context.js');
          function Harness() {
            const [items,setItems]=React.useState([{id:1,description:'Living room wall repair and finishing',quantity:2,rate:100,custom_unit:'Job',custom_service_category:'Repair',calculation_method:'MANUAL'}]);
            return React.createElement(Rows,{items,form:{discount_mode:'LINE'},units:[],popupOnly:true,onEdit:()=>{},onChange:(item,key,value)=>setItems(current=>current.map(line=>({...line,[key]:value})))});
          }
          createRoot(document.getElementById('check')).render(React.createElement(AuthContext.Provider,{value:{user:null}},React.createElement(LanguageProvider,null,React.createElement(Harness))));
        }''')
        page.get_by_role('heading', name='Work-item pricing').wait_for()
        assert page.locator('input,select').count() == 0
        page.screenshot(path=str(out / f'{width}-review.png'), full_page=True)
        if width < 768:
            page.get_by_role('button', name='Open work item 1').click()
        else:
            page.get_by_role('button', name='Edit pricing for work item 1').click()
        page.get_by_role('dialog').wait_for()
        page.get_by_role('spinbutton', name='Line 1 rate', exact=True).fill('250')
        assert page.get_by_role('spinbutton', name='Line 1 rate', exact=True).input_value() == '250'
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        page.screenshot(path=str(out / f'{width}-popup.png'), full_page=True)
        page.get_by_role('button', name='Done', exact=True).click()
        assert page.locator('dialog[open]').count() == 0
        assert page.locator('input,select').count() == 0
        print(f'{width}px: read-only review, popup editing, dismissal, overflow passed')
    browser.close()
