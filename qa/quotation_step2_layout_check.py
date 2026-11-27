from pathlib import Path
import sys
from playwright.sync_api import sync_playwright, expect

out = Path(__file__).parent / 'quotation-step2-layout'
out.mkdir(exist_ok=True)
with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_page()
    page.set_default_timeout(10000)
    errors = []
    page.on('pageerror',lambda error: errors.append(str(error)))
    page.route('**/step2-layout-audit',lambda route: route.fulfill(content_type='text/html',body='<html><body><div id="check"></div></body></html>'))
    for width in ([int(value) for value in sys.argv[1:] if value.isdigit()] or [360,390,430,768,1440]):
        page.set_viewport_size({'width':width,'height':1000})
        page.goto('http://127.0.0.1:5173/step2-layout-audit')
        page.evaluate('''async () => {
          const Refresh=await import('/@react-refresh');Refresh.default.injectIntoGlobalHook(window);
          window.$RefreshReg$=()=>{};window.$RefreshSig$=()=>type=>type;window.__vite_plugin_react_preamble_installed__=true;
          const {mountAudit}=await import('/src/preview/quotationAudit.mjs');await mountAudit('QuotationBuilder',{measured:true});
        }''')
        page.get_by_role('button',name='Continue',exact=True).click()
        expect(page.get_by_role('button',name='Add Painting Item',exact=True)).to_be_visible()
        if width < 768:
            expect(page.locator('.gq-assignment-card')).to_have_count(4)
            expect(page.get_by_role('table',name='Quotation line items',exact=True)).to_have_count(0)
            scope=page.locator('.gq-mobile-item-scope').first
            before=scope.evaluate('e=>({color:getComputedStyle(e).color,background:getComputedStyle(e).backgroundColor,align:getComputedStyle(e).textAlign})')
            assert before['align']=='left'
            page.get_by_role("button",name="View details for Bedrooms Walls",exact=True).hover()
            after=scope.evaluate('e=>({color:getComputedStyle(e).color,background:getComputedStyle(e).backgroundColor,align:getComputedStyle(e).textAlign})')
            assert before==after, 'Room/surface hover must not change colours or alignment'
            assert page.locator('.gq-mobile-item-description').count()==0
            assert page.locator('.gq-mobile-item-meta').first.inner_text()=='No. of coats: 2'
            boxes=page.locator('.gq-mobile-item-specs').first.evaluate('e=>({paint:e.querySelector(".gq-mobile-item-product").getBoundingClientRect().toJSON(),coats:e.querySelector(".gq-mobile-item-meta").getBoundingClientRect().toJSON()})')
            assert boxes['paint']['x']+boxes['paint']['width'] <= boxes['coats']['x']
            assert abs(boxes['paint']['y']-boxes['coats']['y']) < 4
            page.mouse.move(0,0)
            page.screenshot(path=str(out/f'{width}-cards.png'))
            card_view=page.get_by_role('button',name='View details for Bedrooms Walls',exact=True)
            card_view.click(position={'x':20,'y':card_view.bounding_box()['height']-20})
            details=page.get_by_role('dialog',name='Bedrooms Walls',exact=True)
            expect(details).to_be_visible()
            full_content=details.locator('.gq-final-detail-list').inner_text()
            assert all(label in full_content for label in ['Product','Brand','Description','Quantity','Coats','Rate','Amount'])
            details.get_by_role('button',name='Close',exact=True).click()
            expect(card_view).to_be_focused()
            page.keyboard.press('Enter')
            expect(details).to_be_visible()
            details.get_by_role('button',name='Close',exact=True).click()
        else:
            expect(page.get_by_role('table',name='Quotation line items',exact=True)).to_be_visible()
            expect(page.locator('.gq-assignment-card')).to_have_count(0)
            expect(page.locator('.gq-assignment-line-items tbody tr')).to_have_count(4)
            assert page.locator('.gq-assignment-line-items thead th').first.evaluate('e=>parseFloat(getComputedStyle(e).fontSize)') <= 11
            assert page.locator('.gq-assignment-line-items thead th').all_text_contents() == ['Room / Area','Service','Surface','Brand','Description','Quantity','Coats','Rate','Amount','Actions']
            assert page.locator('.gq-assignment-line-items thead th').first.evaluate('e=>getComputedStyle(e).whiteSpace') == 'nowrap'
        trigger=page.get_by_role('button',name='Actions for Bedrooms Walls',exact=True)
        trigger.scroll_into_view_if_needed()
        trigger.focus()
        page.keyboard.press('ArrowDown')
        menu=page.get_by_role('menu',name='Actions for Bedrooms Walls',exact=True)
        expect(menu).to_be_visible()
        expect(menu.get_by_role('menuitem',name='View',exact=True)).to_be_focused()
        page.keyboard.press('ArrowDown')
        expect(menu.get_by_role('menuitem',name='Edit',exact=True)).to_be_focused()
        page.keyboard.press('Escape')
        expect(menu).not_to_be_visible()
        expect(trigger).to_be_focused()
        trigger.click()
        expect(menu.get_by_role('menuitem')).to_have_count(3)
        page.screenshot(path=str(out/f'{width}-actions.png'))
        menu.get_by_role('menuitem',name='View',exact=True).click()
        expect(page.get_by_role('dialog',name='Bedrooms Walls',exact=True)).to_be_visible()
        if width < 768:
            assert page.get_by_role('dialog').locator('.gq-final-detail-list').inner_text()==full_content
        page.get_by_role('dialog').get_by_role('button',name='Close',exact=True).click()
        trigger.click()
        menu.get_by_role('menuitem',name='Edit',exact=True).click()
        expect(page.get_by_role('dialog',name='Edit Painting Item',exact=True)).to_be_visible()
        page.get_by_role('spinbutton',name='Rate',exact=True).fill('21')
        page.get_by_role('button',name='Save Changes',exact=True).click()
        expect(page.get_by_role('dialog')).to_have_count(0)
        trigger.click()
        page.once('dialog',lambda dialog:dialog.dismiss())
        menu.get_by_role('menuitem',name='Delete',exact=True).click()
        expect(trigger).to_be_visible()
        trigger.click()
        page.once('dialog',lambda dialog:dialog.accept())
        menu.get_by_role('menuitem',name='Delete',exact=True).click()
        expect(trigger).to_have_count(0)
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
        print(f'{width}px: step 2 layout, menu keyboard controls, view/edit and confirmed delete passed',flush=True)
    assert not errors,errors
    browser.close()
