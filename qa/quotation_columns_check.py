from pathlib import Path
import sys
from playwright.sync_api import sync_playwright

out=Path(__file__).parent/'quotation-columns'
out.mkdir(exist_ok=True)
headers=['Service / Product Category','Room / Area & Surface','Description','Brand / Product','Coats','Sqft','Rate','Total','Actions']
with sync_playwright() as p:
    browser=p.chromium.launch()
    page=browser.new_page()
    page.set_default_timeout(10000)
    errors=[]
    page.on('pageerror',lambda error:(errors.append(str(error)),print(str(error),flush=True)))
    page.route('**/quotation-columns-audit',lambda route:route.fulfill(content_type='text/html',body='<html><body><div id="check"></div></body></html>'))
    def mount(name):
        page.goto('http://127.0.0.1:5173/quotation-columns-audit')
        page.evaluate('''async name=>{
          const Refresh=await import('/@react-refresh');Refresh.default.injectIntoGlobalHook(window);
          window.$RefreshReg$=()=>{};window.$RefreshSig$=()=>type=>type;window.__vite_plugin_react_preamble_installed__=true;
          const {mountAudit}=await import('/src/preview/quotationAudit.mjs');await mountAudit(name,{measured:true});
        }''',name)
    for width in ([int(value) for value in sys.argv[1:] if value.isdigit()] or [360,390,430,768,1440]):
        page.set_viewport_size({'width':width,'height':900})
        mount('QuotationBuilder')
        assert page.get_by_role('heading',name='Measurements',exact=True).count()==0
        page.get_by_role('button',name='Continue',exact=True).click()
        page.get_by_role('button',name='Continue',exact=True).click()
        heading=page.get_by_role('heading',name='Review & Finalize',exact=True)
        heading.wait_for()
        assert 'Measurement version' in heading.locator('..').inner_text()
        assert page.locator('.lsq-details dt').filter(has_text='Measurement version').count()==0
        assert page.get_by_label('Edit pricing for work item 1',exact=True).count()==0
        assert page.get_by_text('Net amounts include line discounts.',exact=False).count()==0
        assert page.get_by_text('Line + Overall applies line discounts first',exact=False).count()==0
        if width >= 768:
            assert page.locator('.qp-ordered-table thead th').all_text_contents()==headers
            assert page.locator('.qp-ordered-table input').count()==0
            assert page.locator('.qp-ordered-table th').nth(5).evaluate('(e)=>getComputedStyle(e).whiteSpace')=='nowrap'
            assert page.locator('.qp-ordered-table th').first.evaluate('(e)=>getComputedStyle(e).fontSize')=='11px'
        heading.scroll_into_view_if_needed()
        page.screenshot(path=str(out/f'{width}-review.png'))
        page.locator('.qp-pricing').screenshot(path=str(out/f'{width}-pricing.png'))
        page.get_by_role('button',name='Preview quotation',exact=True).click()
        preview=page.get_by_role('dialog',name='Quotation preview',exact=True)
        preview.wait_for()
        assert preview.locator('.quotation-document-table th').all_text_contents()==headers[:8]
        if width >= 768:
            preview.locator('.quotation-document-region').screenshot(path=str(out/f'{width}-preview.png'))
        else:
            preview.locator('.quotation-document-mobile article').first.screenshot(path=str(out/f'{width}-preview.png'))
        page.get_by_role('button',name='Close quotation preview',exact=True).click()
        if width < 768:
            page.locator('.qp-pricing').get_by_label('View work item 1',exact=True).click()
            page.get_by_role('dialog').get_by_label('Edit specifications for work item 1',exact=True).click()
        else:
            page.get_by_label('Edit specifications for work item 1',exact=True).click()
        page.get_by_role('dialog').wait_for()
        assert page.get_by_role('dialog').get_by_label('Rate',exact=True).is_enabled()
        for screen in ['QuotationDetail','CustomerQuotation']:
            mount(screen)
            page.locator('.quotation-document-table').wait_for(state='attached')
            assert page.locator('.quotation-document-table th').all_text_contents()==headers
            if screen == 'QuotationDetail':
                assert page.get_by_text('Service areas:',exact=False).count()==0
                assert page.get_by_text('QA service area',exact=False).count()==0
                panel=page.locator('.quotation-party-header')
                parties=panel.locator('.quotation-party-details')
                assert parties.get_by_text('Customer details',exact=True).is_visible()
                assert parties.get_by_text('Property details',exact=True).is_visible()
                assert parties.evaluate('(e)=>getComputedStyle(e).textAlign')=='left'
                panel_box=panel.bounding_box();party_box=parties.bounding_box()
                assert abs(party_box['x']-panel_box['x']-24)<2
                identity=page.locator('.quotation-identity-text')
                assert identity.evaluate('(e)=>getComputedStyle(e).textAlign')=='left'
                assert 'Version 1' in identity.locator('.quotation-identity-label span').inner_text()
                assert 'Oct 2026' in identity.locator('.quotation-identity-label span').inner_text()
                assert identity.locator('.quotation-identity-label span').inner_text().startswith('(')
                page.locator('.quotation-sheet').screenshot(path=str(out/f'{width}-quotation-header.png'))
                if width >= 768:
                    company_box=panel.locator('.quotation-contractor-details').bounding_box()
                    assert party_box['x']+party_box['width'] < company_box['x']
                    assert abs(party_box['y']-company_box['y'])<2
                panel.screenshot(path=str(out/f'{width}-quotation-parties.png'))
            if width >= 768:
                assert page.locator('.quotation-document-table th').first.evaluate('(e)=>getComputedStyle(e).fontSize')=='11px', (screen,page.locator('.quotation-document-table th').first.evaluate('(e)=>getComputedStyle(e).fontSize'))
                assert page.locator('.quotation-document-table th').nth(5).evaluate('(e)=>getComputedStyle(e).whiteSpace')=='nowrap'
                table=page.locator('.quotation-document-table')
                borders=table.locator('th,td').evaluate_all('cells=>cells.map(e=>({top:getComputedStyle(e).borderTopWidth,right:getComputedStyle(e).borderRightWidth,bottom:getComputedStyle(e).borderBottomWidth,left:getComputedStyle(e).borderLeftWidth}))')
                assert all(all(float(value.replace('px',''))==0 for value in cell.values()) for cell in borders), borders
                colors=table.locator('tbody tr').evaluate_all('rows=>rows.map(e=>getComputedStyle(e).backgroundColor)')
                assert colors[0]!=colors[1],colors
                radius=page.locator('.quotation-document-region').evaluate('e=>parseFloat(getComputedStyle(e).borderRadius)')
                assert radius>0
                original=table.evaluate('e=>e.style.getPropertyValue("--bp-brand")')
                table.evaluate('e=>e.style.setProperty("--bp-brand","#7c3aed")')
                changed=table.locator('tbody tr').nth(1).evaluate('e=>getComputedStyle(e).backgroundColor')
                assert changed!=colors[1], (colors,changed)
                table.evaluate('(e,value)=>value?e.style.setProperty("--bp-brand",value):e.style.removeProperty("--bp-brand")',original)
                page.locator('.quotation-document-region').screenshot(path=str(out/f'{width}-{screen}.png'))
            else:
                assert page.locator('.quotation-document-card-metrics').first.locator('small').all_text_contents()==['Quantity','Rate','Amount']
                metrics=page.locator('.quotation-document-card-metrics').first.locator(':scope > span').all()
                boxes=[metric.bounding_box() for metric in metrics]
                assert max(box['width'] for box in boxes)-min(box['width'] for box in boxes)<2
                page.locator('.quotation-document-mobile article').first.screenshot(path=str(out/f'{width}-{screen}.png'))
            assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
            page.get_by_label('View work item 1',exact=True).filter(visible=True).click()
            page.get_by_role('dialog').wait_for()
            details=page.get_by_role('dialog').locator('.quotation-document-detail-grid')
            for label in ['Service / Product Category','Room / Area & Surface','Description','Brand / Product','Coats','Sqft','Unit','Rate','Total']:
                assert details.get_by_text(label,exact=True).is_visible()
            assert details.get_by_text('Painting Process',exact=True).count()==0
            page.get_by_role('dialog').screenshot(path=str(out/f'{width}-{screen}-details.png'))
            page.keyboard.press('Escape')
        print(f'{width}px: review metadata, icon actions, smaller headings and saved/customer quotation columns passed',flush=True)
    assert not errors,errors
    browser.close()
