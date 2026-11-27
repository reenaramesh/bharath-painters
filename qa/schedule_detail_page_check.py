"""Real same-tab schedule URL, compact scope rows and category filter QA."""
import json
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

root = Path(__file__).resolve().parents[1]
metadata = json.loads((root / 'backend/.qa-temp/schedule-browser-session.json').read_text())
output = root / 'docs/previews/schedule-detail-page-2026-10-27'
output.mkdir(parents=True, exist_ok=True)
base = 'http://127.0.0.1:5178'
expect.set_options(timeout=20000)


def authenticated_context(browser, role):
    context = browser.new_context(viewport={'width':1440, 'height':1000})
    context.add_init_script('const session=' + json.dumps(metadata['sessions'][role]) + ';' + """
      if (location.protocol === 'http:' || location.protocol === 'https:') {
      localStorage.setItem('bharath_user',JSON.stringify(session.user));
      localStorage.setItem('bharath_access',session.access);
      localStorage.setItem('bharath_refresh',session.refresh);
      }
    """)
    return context


with sync_playwright() as runner:
    browser = runner.chromium.launch()
    context = authenticated_context(browser, 'contractor')
    failures = []
    def watch(opened):
        opened.on('pageerror', lambda error: failures.append(str(error)))
        opened.on('console', lambda message: failures.append(message.text) if message.type == 'error' else None)
    context.on('page', watch)
    page = context.new_page()
    page.goto(base + '/work-schedules')
    link = page.get_by_role('link', name='STEPS-TEST', exact=True)
    expect(link).not_to_have_attribute('target','_blank')
    link.click()
    detail = page
    detail.wait_for_url(f"**/work-schedules/{metadata['schedule']}")
    assert len(context.pages)==1, 'Schedule navigation must stay in the current tab'
    table = detail.locator('.quotation-document-table')
    expect(table.locator('tbody tr')).to_have_count(2)
    expect(table.get_by_role('columnheader').filter(has_text='Service / Product Category')).to_be_visible()
    expect(detail.locator('.swi-lines > details')).to_have_count(2)
    expect(detail.locator('.schedule-work-items textarea')).to_have_count(0)
    first_line=detail.locator('.swi-lines > details').first
    first_line.get_by_label('Work step 1',exact=True).fill('Surface preparation')
    first_line.get_by_role('checkbox',name='Mark Surface preparation completed',exact=True).check()
    with detail.expect_response(lambda response: response.request.method=='PATCH' and '/work-items/' in response.url) as saved:
        first_line.get_by_role('button',name='Save update',exact=True).click()
    assert saved.value.status==200
    payload=saved.value.request.post_data_json
    assert payload['note']=='PRIVATE-SCHEDULE-QA-NOTE', 'Existing note must survive checklist saves'
    assert payload['steps'][0]['label']=='Surface preparation'
    detail.reload()
    expect(detail.locator('.swi-lines > details').first.get_by_label('Work step 1',exact=True)).to_have_value('Surface preparation')
    category = detail.get_by_role('combobox',name='Service / Product Category',exact=True)
    category.select_option('painting')
    expect(table.locator('tbody tr')).to_have_count(1)
    expect(table).to_contain_text('Living room walls')
    expect(detail.locator('.swi-lines > details')).to_have_count(1)
    category.select_option('cleaning')
    expect(table).to_contain_text('Floor cleaning')
    expect(detail.locator('.swi-lines')).not_to_contain_text('Living room walls')
    empty_action=detail.locator('.swi-empty-action').filter(has_text='No steps yet')
    expect(empty_action.get_by_role('button',name='Add custom step',exact=True)).to_be_visible()
    empty_action.screenshot(path=str(output/'empty-step-inline.png'))
    empty_action.get_by_role('button',name='Add custom step',exact=True).focus()
    detail.keyboard.press('Enter')
    cleaning=detail.locator('.swi-lines > details').first
    expect(cleaning.get_by_label('Work step 1',exact=True)).to_be_visible()
    expect(cleaning.get_by_label('Work step 1',exact=True)).to_be_focused()
    expect(cleaning.locator('.swi-step-name')).to_have_count(1)
    cleaning.get_by_label('Work step 1',exact=True).fill('Clean floor')
    with detail.expect_response(lambda response: response.request.method=='PATCH' and '/work-items/' in response.url) as cleaning_saved:
        cleaning.get_by_role('button',name='Save update',exact=True).click()
    assert cleaning_saved.value.status==200
    detail.get_by_role('tab', name='Status', exact=True).click()
    expect(detail.locator('.swi-status-notes')).to_contain_text('60.00')
    expect(detail.locator('.swi-status-notes')).not_to_contain_text('120.00')
    category.select_option('')
    expect(table.locator('tbody tr')).to_have_count(2)
    detail.get_by_role('tab',name='Checklist',exact=True).click()
    table.get_by_role('button',name='View work item 1',exact=True).click()
    expect(detail.get_by_role('dialog')).to_be_visible()
    expect(detail.get_by_role('dialog')).to_contain_text('Living room walls')
    detail.get_by_role('dialog').get_by_role('button',name='Close',exact=True).click()
    for width in [1440,768,430,390,360]:
        detail.set_viewport_size({'width':width,'height':1000})
        assert detail.evaluate('document.documentElement.scrollWidth <= innerWidth'), f'Overflow at {width}'
        if width < 768:
            expect(detail.locator('.swi-scope-mobile').first).to_be_visible()
            header=detail.locator('.swi-scope-mobile').first
            expect(header.locator('strong').nth(0)).to_have_text('Living room, Bedroom')
            expect(header.locator('strong').nth(3)).to_have_text('Interior painting')
            expect(header.locator('strong').nth(4)).to_have_text('Interior emulsion')
            layout=detail.locator('.swi-task').first.evaluate('''el=>{
              const check=el.querySelector('.swi-check-target').getBoundingClientRect();
              const status=el.querySelector('.swi-status-field').getBoundingClientRect();
              return {stacked:status.top>=check.bottom, fits:el.scrollWidth<=el.clientWidth};
            }''')
            assert layout['stacked'] and layout['fits'], f'Mobile card layout failed at {width}: {layout}'
            assert detail.locator('.swi-line-heading').first.evaluate('el=>el.scrollWidth<=el.clientWidth'), f'Scope needs horizontal scroll at {width}'
        else:
            assert detail.locator('.swi-scope-inline').first.evaluate('el=>getComputedStyle(el).whiteSpace')=='nowrap'
            expect(detail.locator('.swi-scope-inline').first).to_contain_text('Living room, Bedroom')
            expect(detail.locator('.swi-scope-inline').first).to_contain_text('Interior painting')
            expect(detail.locator('.swi-scope-inline').first).to_contain_text('Interior emulsion')
        detail.set_viewport_size({'width':width,'height':3000})
        detail.evaluate('window.scrollTo(0,0)')
        detail.locator('[aria-label="Scheduled quotation items"]').screenshot(path=str(output / f'items-{width}.png'))
        detail.locator('.schedule-work-items').screenshot(path=str(output / f'checklist-{width}.png'))
        assert detail.locator('.swi-check-target input').first.evaluate('el=>el.getBoundingClientRect().width') <= (22 if width<768 else 18)
        assert detail.locator('.swi-step-name').first.evaluate('el=>el.getBoundingClientRect().height') <= (44 if width<768 else 36)
    customer_context = authenticated_context(browser,'customer')
    customer = customer_context.new_page()
    customer.goto(base + f"/work-schedules/{metadata['schedule']}")
    expect(customer.locator('.quotation-document-table tbody tr')).to_have_count(2)
    customer.get_by_role('combobox',name='Service / Product Category',exact=True).select_option('painting')
    expect(customer.locator('.quotation-document-table tbody tr')).to_have_count(1)
    expect(customer.locator('.quotation-document-table')).to_contain_text('Living room walls')
    expect(customer.locator('.schedule-work-items textarea')).to_have_count(0)
    expect(customer.locator('.schedule-work-items')).not_to_contain_text('PRIVATE-SCHEDULE-QA-NOTE')
    expect(customer.get_by_role('button',name='Start work',exact=True)).to_have_count(0)
    customer.goto(base + '/work-schedules/999999')
    expect(customer.get_by_text('Work schedule unavailable',exact=True)).to_be_visible()
    assert not failures, failures
    result={'same_tab_detail_url':True,'quotation_header_room_service_product_names':True,'desktop_single_line_scope':True,'mobile_cards_without_horizontal_scroll':True,'mobile_checkbox_above_status':True,'add_step_beside_no_steps_and_keyboard_activation':True,'quotation_table_reused':True,'compact_checklist_without_note_editor':True,'step_edits_persist_and_preserve_existing_notes':True,'category_filters_items_checklist_and_status':True,'customer_privacy':True,'unknown_schedule_empty_state':True,'widths':[1440,768,430,390,360],'page_errors':failures}
    (output/'result.json').write_text(json.dumps(result,indent=2))
    print(json.dumps(result,indent=2))
    browser.close()
