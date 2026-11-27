"""Focused visual/component supplements, synthetic fixtures and no backend."""
import argparse
import json
from playwright.sync_api import sync_playwright, expect
from premium_ui_check import BASE, OUT, WIDTHS, load_bundle, new_actor, visit, shot, inspect


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.parse_args()
    result={'checks':[], 'errors':[], 'interactions':[], 'fixture_limitations':{},'backend_requests':0}
    with sync_playwright() as p:
        browser=p.chromium.launch(headless=True)
        bundle=load_bundle(browser)
        bundle['responses']['/quotations/chat/conversations/']=[{'id':711,'customer_id':711,'customer_name':'Synthetic QA customer','customer_mobile':'9000000712','unread_count':0,'last_message':'Synthetic QA message','last_message_at':bundle['quote']['created_at'],'safety_notice_acknowledged':True}]
        bundle['responses']['/quotations/chat/conversations/711/messages/']=[{'id':711,'text':'Synthetic QA message for composer layout inspection.','is_mine':False,'created_at':bundle['quote']['created_at'],'attachments':[]}]
        context,page,api=new_actor(browser,bundle,'CONTRACTOR',result['errors'])
        try:
            visit(page,'/messages?conversation=711')
            composer=page.get_by_role('textbox',name='Write a message',exact=True)
            expect(composer).to_be_visible()
            expect(page.get_by_role('button',name='Open quick actions',exact=True)).to_have_count(0)
            for width in WIDTHS:
                page.set_viewport_size({'width':width,'height':1000})
                composer.fill('Synthetic QA draft\nSecond line for composer sizing')
                composer.focus()
                result['checks'].append(inspect(page,'CONTRACTOR','/messages?conversation=711',width))
                bounds=composer.bounding_box()
                assert bounds and bounds['y']+bounds['height'] <= 1001, ('composer below viewport',width,bounds)
                assert page.evaluate("matchMedia('(prefers-reduced-motion: reduce)').matches")
                if width in [390,1440]: shot(page,f'contractor-messages-thread-{width}')
            result['interactions'].append('Populated message thread, multiline draft and focused composer at six widths; no send')
            visit(page,'/customers')
            page.set_viewport_size({'width':1440,'height':1000})
            page.evaluate("window.dispatchEvent(new CustomEvent('bp-app-theme-changed',{detail:{app_primary_color:'#245B75',app_accent_color:'#508398'}}))")
            expect(page.locator('.bp-premium-app')).to_have_attribute('data-ui-custom-theme','true')
            theme=page.evaluate("""()=>{const s=e=>getComputedStyle(e).backgroundColor;return {button:s(document.querySelector('main .people-primary-action,main .bp-button-primary')),navigation:s(document.querySelector('.ws-nav-link.is-active'))}}""")
            assert theme=={'button':'rgb(36, 91, 117)','navigation':'rgb(36, 91, 117)'},theme
            result['interactions'].append({'custom_theme_event_computed_colors':theme})
            visit(page,'/customers')
            assert page.locator('.bp-premium-app').get_attribute('data-ui-custom-theme') is None
            customer_context,customer_page,customer_api=new_actor(browser,bundle,'CUSTOMER',result['errors'])
            visit(customer_page,'/customer-dashboard')
            for width in [360,390,430,1440]:
                customer_page.set_viewport_size({'width':width,'height':1000})
                amounts=customer_page.locator('.customer-payment-summary .bp-stat-card strong').evaluate_all("""els=>els.map(e=>{const r=e.getBoundingClientRect(),s=getComputedStyle(e);return {text:e.textContent,height:r.height,line_height:parseFloat(s.lineHeight),width:e.clientWidth,scroll_width:e.scrollWidth,nowrap:s.whiteSpace}})""")
                assert amounts and all(a['scroll_width']<=a['width']+1 and a['height']<=a['line_height']+1 for a in amounts),(width,amounts)
                result['checks'].append(inspect(customer_page,'CUSTOMER','/customer-dashboard#payment-values',width))
                result['interactions'].append({'payment_values_single_line_width':width,'amounts':amounts})
                if width in [390,1440]:shot(customer_page,f'customer-dashboard-{width}',full=True)
            customer_context.close()
            for section in ['contractors','applicators','customers']:
                original=bundle['admin'][section][0]
                bundle['admin'][section]=[{**original,'id':711,'last_activity_at':'2026-10-29T04:30:00Z'}, {**original,'id':712,'name':'QA never active','last_activity_at':None}]
            admin_context,admin_page,admin_api=new_actor(browser,bundle,'ADMIN',result['errors'])
            for section in ['contractors','applicators','customers']:
                visit(admin_page,'/dashboard?section='+section)
                expect(admin_page.get_by_role('columnheader',name='Last activity',exact=False)).to_be_visible()
                expect(admin_page.get_by_role('cell',name='No recorded activity',exact=True)).to_be_visible()
                activity=admin_page.get_by_role('cell').filter(has_text=__import__('re').compile(r'29 Oct 2026.*10:00:00'))
                expect(activity).to_have_count(1)
                assert __import__('re').search(r'IST|GMT\+5:30',activity.inner_text()),activity.inner_text()
                for width in [390,1440]:
                    admin_page.set_viewport_size({'width':width,'height':1000})
                    activity.scroll_into_view_if_needed()
                    result['checks'].append(inspect(admin_page,'ADMIN','/dashboard?section='+section,width))
                    shot(admin_page,f'admin-{section}-last-activity-{width}')
                result['interactions'].append({'admin_directory':section,'formatted_last_activity':activity.inner_text(),'null_state':'No recorded activity'})
            admin_context.close()
            # Isolated production component: test keyboard semantics without creating
            # quotation rooms or business records merely to reach this control.
            page.route('**/__premium-component__', lambda r:r.fulfill(content_type='text/html',body='<html><body><div id="root"></div></body></html>'))
            page.goto(BASE+'/__premium-component__')
            page.evaluate("""async()=>{const R=(await import('/@react-refresh')).default;R.injectIntoGlobalHook(window);window.$RefreshReg$=()=>{};window.$RefreshSig$=()=>type=>type;window.__vite_plugin_react_preamble_installed__=true;}""")
            page.evaluate("async()=> (await import('/src/preview/premiumAudit.mjs')).mountSearchableSelectFixture(document.getElementById('root'))")
            combo=page.get_by_role('combobox',name='QA room selector')
            combo.focus();combo.press('ArrowDown')
            expect(combo).to_have_attribute('aria-expanded','true')
            expect(combo).to_have_attribute('aria-activedescendant',__import__('re').compile('.+-0'))
            combo.press('ArrowDown');combo.press('Enter')
            expect(combo).to_have_value('QA second room')
            expect(combo).to_have_attribute('aria-expanded','false')
            combo.press('ArrowDown');combo.press('Escape')
            expect(combo).to_have_attribute('aria-expanded','false')
            combo.press('ArrowDown');combo.press('Tab')
            expect(combo).to_have_attribute('aria-expanded','false')
            result['interactions'].append('Isolated SearchableSelect: ArrowDown, active descendant, Enter selection, Escape and Tab dismissal')
        except Exception as error:
            result['errors'].append(str(error))
            raise
        finally:
            result['fixture_limitations']=sorted(set(api.unknown))
            result['blocked_mutations']=api.mutations
            context.close()
            result['passed']=all(x['passed'] for x in result['checks']) and not result['errors']
            (OUT/'supplement.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
            browser.close()
    print(json.dumps(result,indent=2))


if __name__=='__main__': main()

