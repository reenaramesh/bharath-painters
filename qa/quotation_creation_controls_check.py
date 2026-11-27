from pathlib import Path
from playwright.sync_api import sync_playwright

out=Path(__file__).parent/'quotation-controls'
out.mkdir(exist_ok=True)
with sync_playwright() as p:
    browser=p.chromium.launch()
    page=browser.new_page()
    page.set_default_timeout(10000)
    errors=[]
    page.on('pageerror',lambda error:(errors.append(str(error)),print(str(error),flush=True)))
    page.route('**/quotation-controls-audit',lambda route:route.fulfill(content_type='text/html',body='<html><body><div id="check"></div></body></html>'))
    def mount(mode):
        page.goto('http://127.0.0.1:5173/quotation-controls-audit')
        page.evaluate('''async mode=>{
          const Refresh=await import('/@react-refresh');Refresh.default.injectIntoGlobalHook(window);
          window.$RefreshReg$=()=>{};window.$RefreshSig$=()=>type=>type;window.__vite_plugin_react_preamble_installed__=true;
          if(mode==='builder') {const {mountAudit}=await import('/src/preview/quotationAudit.mjs');await mountAudit('QuotationBuilder',{measured:true,create:true});}
          else {const {mountApplicationControlsAudit}=await import('/src/preview/applicationControlsAudit.mjs');mountApplicationControlsAudit(mode);}
          await import('/src/styles/reference-theme.css');
        }''',mode)
    for width in [360,390,430,1440]:
        page.set_viewport_size({'width':width,'height':900})
        mount('builder')
        page.get_by_role('heading',name='Create quotation',exact=True).wait_for()
        assert page.locator('.bp-page-description').count()==0
        customer=page.locator('.quotation-selection-field').first
        customer.locator('label').click()
        assert page.get_by_role('dialog').count()==0
        assert page.get_by_label('Customer',exact=True).evaluate('(e)=>e===document.activeElement')
        header=customer.locator(':scope > span').first
        label=header.locator('label').bounding_box();button=header.get_by_role('button').bounding_box();box=header.bounding_box()
        header.click(position={'x':(label['x']+label['width']+button['x'])/2-box['x'],'y':box['height']/2})
        assert page.get_by_role('dialog').count()==0
        page.get_by_role('button',name='New Customer',exact=True).click()
        page.get_by_role('dialog').wait_for()
        page.keyboard.press('Escape')
        page.get_by_role('button',name='Srinivasa Rao and Family',exact=False).first.click()
        prop=page.locator('.quotation-selection-field').nth(1)
        header=prop.locator(':scope > span').first
        label=header.locator('label').bounding_box();button=header.get_by_role('button').bounding_box();box=header.bounding_box()
        header.click(position={'x':(label['x']+label['width']+button['x'])/2-box['x'],'y':box['height']/2})
        assert page.get_by_role('dialog').count()==0
        page.get_by_role('button',name='Add Property',exact=True).click()
        page.get_by_role('dialog').wait_for()
        page.keyboard.press('Escape')
        page.screenshot(path=str(out/f'{width}-selection.png'))
        mount('CONTRACTOR')
        page.get_by_role('heading',name='Quick actions').wait_for()
        labels=page.locator('.bp-dashboard-shortcut-items > :is(a,button) .bp-shortcut-label').all_text_contents()
        assert labels[0]=='Area',labels
        assert labels[-1]=='Scan QR',labels
        assert page.locator('.bp-field-help').count()==0
        assert page.get_by_text('Name is required',exact=True).is_visible()
        field=page.get_by_label('Customer name',exact=True)
        error_id=field.get_attribute('aria-describedby')
        assert page.locator(f'[id="{error_id}"]').inner_text()=='Name is required'
        page.screenshot(path=str(out/f'{width}-shortcuts.png'))
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
        print(f'{width}px: intentional creation buttons, labeled controls, shortcut order and validation passed',flush=True)
    assert not errors,errors
    browser.close()
