"""Quotation-to-schedule flow against disposable local API and actual React UI."""
from datetime import datetime, timedelta
import json
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

root=Path(__file__).resolve().parents[1]
metadata=json.loads((root/'backend/.qa-temp/schedule-browser-session.json').read_text())
screens=root/'docs/previews/quotation-schedule-actions-2026-10-26'
screens.mkdir(parents=True,exist_ok=True)
base='http://127.0.0.1:5178'
quote=metadata['quotation_actions']

def login(browser,role):
    context=browser.new_context(viewport={'width':1440,'height':1000})
    context.add_init_script('const session='+json.dumps(metadata['sessions'][role])+";localStorage.setItem('bharath_user',JSON.stringify(session.user));localStorage.setItem('bharath_access',session.access);localStorage.setItem('bharath_refresh',session.refresh);")
    return context,context.new_page()

with sync_playwright() as runner:
    browser=runner.chromium.launch()
    context,page=login(browser,'contractor')
    failures=[]
    page.on('pageerror',lambda error:failures.append(str(error)))
    page.goto(f'{base}/quotations/{quote}')
    card=page.get_by_role('region',name='Quotation work schedule')
    expect(card.get_by_text('Dates not set',exact=True)).to_be_visible()
    start=card.get_by_label('Start date')
    today=start.input_value()
    end=(datetime.strptime(today,'%Y-%m-%d')+timedelta(days=2)).strftime('%Y-%m-%d')
    card.get_by_label('End date').fill(end)
    for width in (1440,768,390,360):
        page.set_viewport_size({'width':width,'height':1000})
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'),width
        card.screenshot(path=str(screens/f'quotation-dates-{width}.png'))
    with page.expect_response(lambda r:r.request.method=='POST' and r.url.endswith('/api/jobs/work-schedules/')) as saved:
        card.get_by_role('button',name='Save work dates',exact=True).click()
    assert saved.value.status==201,saved.value.text()
    schedule=saved.value.json()
    assert schedule['quotation']==quote and schedule['scheduling_mode']=='CONTRACTOR'
    assert not schedule['customer_accepted'] and schedule['payment_status']=='NOT_REQUESTED'
    expect(card.get_by_text('Dates set',exact=True)).to_be_visible()
    page.reload()
    expect(card.get_by_label('End date')).to_have_value(end)
    revised=(datetime.strptime(today,'%Y-%m-%d')+timedelta(days=3)).strftime('%Y-%m-%d')
    card.get_by_label('End date').fill(revised)
    expect(card.get_by_role('button',name='Start work',exact=True)).to_be_disabled()
    card.get_by_label('Reason for changing dates').fill('Additional site preparation')
    with page.expect_response(lambda r:r.request.method=='POST' and r.url.endswith('/api/jobs/work-schedules/')) as changed:
        card.get_by_role('button',name='Save work dates',exact=True).click()
    assert changed.value.status in (200,201),changed.value.text()
    assert changed.value.json()['end_date']==revised
    assert changed.value.json()['id']==schedule['id']
    with page.expect_response(lambda r:r.request.method=='POST' and r.url.endswith('/progress/')) as started:
        card.get_by_role('button',name='Start work',exact=True).click()
    assert started.value.status==200,started.value.text()
    expect(card.get_by_text('In progress',exact=True)).to_be_visible()
    expect(card.get_by_label('Start date')).to_have_count(0)
    page.set_viewport_size({'width':1440,'height':1000})
    card.screenshot(path=str(screens/'quotation-started-1440.png'))
    card.get_by_role('link',name='View schedule',exact=True).click()
    record=page.locator('article').filter(has=page.get_by_role('heading',name='QUOTATION-SCHEDULE-QA',exact=True))
    expect(record.get_by_text('In Progress',exact=True)).to_be_visible()
    reference=record.get_by_role('button',name='View quotation',exact=True)
    reference.focus()
    with page.expect_response(lambda r:r.url.split('?')[0].endswith(f'/quotations/{quote}/pdf/')) as pdf:
        page.keyboard.press('Enter')
    assert pdf.value.status==200
    popup=page.get_by_role('dialog',name='PDF preview')
    expect(popup).to_be_visible()
    expect(popup.locator('iframe')).to_be_visible(timeout=30000)
    page.screenshot(path=str(screens/'quotation-reference-1440.png'))
    page.keyboard.press('Escape')
    expect(popup).to_have_count(0)
    expect(reference).to_be_focused()
    for width in (390,360):
        page.set_viewport_size({'width':width,'height':1000})
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        reference.click()
        expect(popup).to_be_visible()
        expect(popup.locator('canvas').first).to_be_visible(timeout=30000)
        expect(popup.locator('.animate-spin')).to_have_count(0,timeout=30000)
        page.screenshot(path=str(screens/f'quotation-reference-{width}.png'))
        popup.get_by_role('button',name='Close PDF preview').click()
        expect(popup).to_have_count(0)
    if record.get_by_role('button',name='View details',exact=True).count():
        record.get_by_role('button',name='View details',exact=True).click()
    page.get_by_text('Work items & progress',exact=True).click()
    line=record.locator('details.swi-line')
    line.get_by_role('button',name='Add custom step',exact=True).click()
    line.get_by_label('Work step 1',exact=True).fill('Correct uneven wall finish')
    line.get_by_role('combobox').select_option('ON_HOLD')
    line.get_by_role('button',name='Save update',exact=True).click()
    expect(record.get_by_text('Work update saved.',exact=True)).to_be_visible()
    for width in (390,360):
        page.set_viewport_size({'width':width,'height':1000})
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        assert line.evaluate("el=>getComputedStyle(el).borderLeftColor")=='rgb(146, 64, 14)'
        record.screenshot(path=str(screens/f'mobile-schedule-card-{width}.png'))
    page.once('dialog',lambda dialog:dialog.accept())
    with page.expect_response(lambda r:r.request.method=='POST' and r.url.endswith('/progress/')) as completed:
        record.get_by_role('button',name='Complete work',exact=True).click()
    assert completed.value.status==200,completed.value.text()
    expect(record.get_by_role('link',name='Create final invoice',exact=True)).to_be_visible()
    record.get_by_role('button',name='Reopen for rework',exact=True).click()
    rework=page.get_by_role('dialog',name='Reopen work',exact=True)
    rework.get_by_label('Issues and rework plan').fill('Uneven finish at edge; sand, prime and repaint.')
    with page.expect_response(lambda r:r.request.method=='POST' and r.url.endswith('/progress/')) as reopened:
        rework.get_by_role('button',name='Reopen work',exact=True).click()
    assert reopened.value.status==200,reopened.value.text()
    expect(record.get_by_role('button',name='Complete work',exact=True)).to_be_visible()
    history=record.locator('.qsc-rework-history')
    history.locator('summary').click()
    expect(history.get_by_text('Uneven finish at edge; sand, prime and repaint.',exact=True)).to_be_visible()
    page.once('dialog',lambda dialog:dialog.accept())
    with page.expect_response(lambda r:r.request.method=='POST' and r.url.endswith('/progress/')) as completed:
        record.get_by_role('button',name='Complete work',exact=True).click()
    assert completed.value.status==200
    record.get_by_role('link',name='Create final invoice',exact=True).click()
    expect(page.get_by_role('dialog').get_by_text('Confirm HSN/SAC codes',exact=True)).to_be_visible()
    page.screenshot(path=str(screens/'invoice-initiation-360.png'))
    page.get_by_role('button',name='Cancel',exact=True).click()
    context.close()
    context,page=login(browser,'customer')
    page.goto(base+f'/work-schedules?quotation={quote}')
    record=page.locator('article').filter(has=page.get_by_role('heading',name='QUOTATION-SCHEDULE-QA',exact=True))
    with page.expect_response(lambda r:r.url.split('?')[0].endswith(f'/customer-portal/quotations/{quote}/pdf/')) as pdf:
        record.get_by_role('button',name='View quotation',exact=True).click()
    assert pdf.value.status==200
    expect(page.get_by_role('dialog',name='PDF preview')).to_be_visible()
    assert not failures,failures
    context.close();browser.close()
print('PASS: quotation dates/start, same schedule ID, PDF popup/focus/customer access, mobile color cards, contractor completion, required rework note/history, recompletion and invoice initiation.')
