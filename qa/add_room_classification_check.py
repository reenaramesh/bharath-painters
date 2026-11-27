from pathlib import Path
from playwright.sync_api import sync_playwright
out=Path(__file__).parent/'room-classification'
out.mkdir(exist_ok=True)
with sync_playwright() as p:
    browser=p.chromium.launch()
    page=browser.new_page()
    page.set_default_timeout(9000)
    errors=[]
    page.on('pageerror',lambda e:errors.append(str(e)))
    page.route('**/room-audit',lambda route:route.fulfill(content_type='text/html',body='<html><body><div id="check"></div></body></html>'))
    def mount(mode=True):
        page.goto('http://127.0.0.1:5173/room-audit')
        page.evaluate('''async mode=>{
          const Refresh=await import('/@react-refresh');Refresh.default.injectIntoGlobalHook(window);
          window.$RefreshReg$=()=>{};window.$RefreshSig$=()=>type=>type;window.__vite_plugin_react_preamble_installed__=true;
          const {mountPaintingAudit}=await import('/src/preview/paintingItemAudit.mjs');mountPaintingAudit(mode,true);
        }''',mode)
    for width in [360,390,490,768,1440]:
        page.set_viewport_size({'width':width,'height':900})
        mount()
        page.get_by_role('button',name='Add Room',exact=True).click()
        assert page.get_by_text('Choose where this room belongs for this property.',exact=False).count()==0
        section=page.get_by_role('combobox',name='Select Section',exact=True)
        assert section.locator('option').all_text_contents()==['Choose section','Interior','Exterior','Other']
        room=page.get_by_role('combobox',name='Select Room / Area',exact=True)
        assert room.is_disabled()
        section.select_option('INTERIOR')
        assert room.locator('option').all_text_contents()==['Choose room / area','Utility']
        room.select_option('Utility')
        section.select_option('EXTERIOR')
        assert room.input_value()==''
        assert room.locator('option').all_text_contents()==['Choose room / area','Terrace']
        room.select_option('Terrace')
        section.select_option('OTHER')
        assert room.input_value()==''
        assert room.locator('option').all_text_contents()==['Choose room / area','Other Area']
        section.select_option('INTERIOR')
        room.select_option('Utility')
        page.screenshot(path=str(out/f'{width}-add-room.png'))
        page.get_by_role('button',name='Next',exact=True).click()
        page.wait_for_function('window.__roomCalls.length===1')
        assert page.evaluate('window.__roomCalls[0].payload.painting_area')=='INTERIOR'
        assert page.evaluate('window.__roomCalls[0].payload.name')=='Utility'
        page.wait_for_timeout(500)
        if page.get_by_role('combobox',name='Painting Area',exact=True).count()==0:
            print(page.locator('body').inner_text(), errors, page.evaluate('window.__roomCalls'),flush=True)
        assert page.get_by_role('combobox',name='Painting Area',exact=True).input_value()=='INTERIOR'
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
        page.screenshot(path=str(out/f'{width}-utility-exterior.png'),full_page=True)
        if width==390:
            mount()
            page.get_by_role('button',name='Add Room',exact=True).click()
            page.get_by_role('combobox',name='Select Section',exact=True).select_option('OTHER')
            page.get_by_role('button',name='New Room',exact=True).click()
            page.get_by_role('textbox',name='Room / Area Name').fill('Custom Utility Corner')
            page.get_by_role('button',name='Next',exact=True).click()
            page.wait_for_function('window.__roomMasterCalls.length===1 && window.__roomCalls.length===1')
            assert page.evaluate('window.__roomMasterCalls[0].painting_area')=='OTHER'
            assert page.evaluate('window.__roomCalls[0].payload.room_type')==23
        mount('masters')
        page.get_by_role('group',name='Room classifications').wait_for()
        assert page.locator('select[aria-label^="Section for "]').count()==0
        assert page.locator('button[aria-label="Edit Shared Room"]').count()==0
        page.locator('button[aria-label="Edit Utility"]:visible').click()
        page.get_by_role('combobox',name='Master Room Classification',exact=True).select_option('EXTERIOR')
        page.get_by_role('button',name='Update',exact=True).click()
        page.wait_for_function('window.__roomMasterCalls.some(call=>call.payload?.painting_area==="EXTERIOR")')
        assert page.get_by_role('button',name='Exterior',exact=True).get_attribute('aria-pressed')=='true'
        page.get_by_role('button',name='Exterior',exact=True).click()
        page.locator('h3:visible, span:visible').filter(has_text='Terrace').first.wait_for()
        page.locator('h3:visible, span:visible').filter(has_text='Utility').first.wait_for()
        page.get_by_role('button',name='Others',exact=True).click()
        page.locator('h3:visible, span:visible').filter(has_text='Other Area').first.wait_for()
        if width==390:
            page.locator('button[aria-label="Edit Other Area"]:visible').click()
            page.get_by_role('combobox',name='Master Room Classification',exact=True).select_option('INTERIOR')
            page.evaluate('window.__ignoreRoomSection=true')
            page.get_by_role('button',name='Update',exact=True).click()
            page.get_by_text('The server did not save the selected section.',exact=False).wait_for()
            assert page.get_by_role('combobox',name='Master Room Classification',exact=True).input_value()=='INTERIOR'
            page.evaluate('window.__ignoreRoomSection=false')
            page.get_by_role('button',name='Update',exact=True).click()
            page.locator('h3:visible, span:visible').filter(has_text='Other Area').first.wait_for()
            assert page.get_by_role('button',name='Interior',exact=True).get_attribute('aria-pressed')=='true'
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
        page.screenshot(path=str(out/f'{width}-room-master.png'),full_page=True)
        print(f'{width}px: section-first flow, filtered room options, switching clears previous room, room save, master groups and overflow passed',flush=True)
    assert not errors,errors
    browser.close()
