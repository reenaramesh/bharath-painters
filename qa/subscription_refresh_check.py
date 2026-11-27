from pathlib import Path
from playwright.sync_api import sync_playwright, expect

out=Path(__file__).parent/'contractor-subscriptions'
out.mkdir(exist_ok=True)
with sync_playwright() as p:
    browser=p.chromium.launch()
    page=browser.new_page()
    page.set_default_timeout(8000)
    errors=[]
    page.on('pageerror',lambda error:(errors.append(str(error)),print(str(error),flush=True)))
    page.route('**/subscription-refresh-audit',lambda route:route.fulfill(content_type='text/html',body='<html><body><div id="check"></div></body></html>'))
    for width in [390,1440]:
        page.set_viewport_size({'width':width,'height':1000})
        page.goto('http://127.0.0.1:5173/subscription-refresh-audit')
        page.evaluate('''async()=>{
          const Refresh=await import('/@react-refresh');Refresh.default.injectIntoGlobalHook(window);
          window.$RefreshReg$=()=>{};window.$RefreshSig$=()=>type=>type;window.__vite_plugin_react_preamble_installed__=true;
          const {default:React}=await import('/node_modules/.vite/deps/react.js');
          const {default:ReactDOM}=await import('/node_modules/.vite/deps/react-dom_client.js');
          const {default:AuthContext}=await import('/src/context/auth-context.js');
          const {LanguageProvider}=await import('/src/i18n/LanguageContext.jsx');
          const {default:api}=await import('/src/api/client.js');
          const {default:Screen}=await import('/src/pages/ContractorPackages.jsx');
          await import('/src/index.css');
          window.__subscriptionPlans=[];window.__subscriptionReads=0;
          api.get=async()=>{window.__subscriptionReads++;return {data:{current:{plan:null,subscription:null,usage:{}},plans:window.__subscriptionPlans,requests:[]}}};
          api.post=async()=>{throw Error('This check blocks subscription purchases');};
          const content=React.createElement('main',{className:'bp-ui',style:{padding:16}},React.createElement(Screen));
          ReactDOM.createRoot(document.getElementById('check')).render(React.createElement(AuthContext.Provider,{value:{user:{id:999999,role:'CONTRACTOR'}}},React.createElement(LanguageProvider,null,content)));
        }''')
        expect(page.get_by_role('heading',name='No active plan',exact=True)).to_be_visible()
        page.evaluate('''()=>{
          window.__subscriptionPlans=[{id:999999,name:'Refresh QA Plan',audience:'CONTRACTOR',price:'100',discounted_price:'100',discount_percentage:'0',measurement_access:true,features:['Measurement access'],quotation_limit:10,employee_limit:2}];
          window.dispatchEvent(new Event('focus'));
        }''')
        expect(page.get_by_role('heading',name='Refresh QA Plan',exact=True)).to_be_visible()
        assert page.evaluate('window.__subscriptionReads') >= 2
        page.evaluate('window.__subscriptionPlans=[]')
        page.get_by_role('button',name='Refresh plans',exact=True).click()
        expect(page.get_by_text('No subscription plans are currently available for your account.',exact=True)).to_be_visible()
        page.screenshot(path=str(out/f'{width}-empty-plans.png'))
        assert not page.get_by_text('Active',exact=True).is_visible()
        print(f'{width}px: plans refresh on return, manual refresh and explicit empty state passed',flush=True)
    assert not errors,errors
    browser.close()
