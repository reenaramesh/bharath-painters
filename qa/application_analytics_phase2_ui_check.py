"""Admin UI checks using actual Phase2 records created by the journey script."""
import json
from pathlib import Path
import re
from playwright.sync_api import sync_playwright, expect
from application_analytics_phase2_check import login, BASE, FIXTURE, token

root=Path(__file__).resolve().parents[1]
output=root/'qa/application-analytics-phase2'
fixture=json.loads(FIXTURE.read_text())
expect.set_options(timeout=20000)
with sync_playwright() as runner:
    browser=runner.chromium.launch()
    context=browser.new_context(viewport={'width':1440,'height':1000},accept_downloads=True)
    page=context.new_page();errors=[]
    page.on('pageerror',lambda error:errors.append(str(error)))
    login(page,fixture['accounts']['admin'],fixture)
    page.goto(BASE+'/application-analytics')
    expect(page.get_by_role('heading',name='Usage over time',exact=True)).to_be_visible()
    expect(page.get_by_role('heading',name='Active engagement over time',exact=True)).to_be_visible()
    page.get_by_role('navigation',name='Analytics sections').get_by_role('button',name='User Analytics',exact=True).click()
    page.get_by_label('Bharath ID',exact=True).fill(fixture['accounts']['contractor']['bharath_id'])
    page.get_by_role('button',name='Search user',exact=True).click()
    page.get_by_role('button',name=re.compile('^'+fixture['accounts']['contractor']['bharath_id']+r'\s')).click()
    expect(page.get_by_role('heading',name='Session timeline',exact=True)).to_be_visible()
    expect(page.locator('.aa-timeline')).to_contain_text('Save Draft')
    first_session=page.get_by_role('region',name='Sessions in the applied filters').get_by_role('button').first
    first_session.click()
    expect(page.get_by_role('button',name='Show all sessions',exact=True)).to_be_visible()
    expect(page.locator('.aa-timeline')).to_contain_text('CONTRACTOR')
    page.get_by_label('Export report',exact=True).select_option('timeline')
    with page.expect_download() as downloaded:
        page.get_by_role('button',name='Export CSV',exact=True).click()
    download=downloaded.value
    download.save_as(str(output/'actual-timeline.csv'))
    assert 'draft_saved' in (output/'actual-timeline.csv').read_text()
    page.get_by_role('navigation',name='Analytics sections').get_by_role('button',name='Journey exploration',exact=True).click()
    expect(page.get_by_role('heading',name='Journey exploration',exact=True)).to_be_visible()
    expect(page.get_by_role('table').filter(has=page.get_by_text('Observed transitions',exact=True))).to_be_visible()
    for width in [1440,768,430,390,360]:
        page.set_viewport_size({'width':width,'height':1000})
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth'),f'Journey overflow {width}'
        page.screenshot(path=str(output/f'journey-{width}.png'),full_page=True,animations='disabled')
        if width==390: page.locator('section').filter(has=page.get_by_role('heading',name='Journey exploration',exact=True)).screenshot(path=str(output/'journey-card-390.png'))
    page.goto(BASE+'/application-analytics/modules/quotations')
    expect(page.get_by_role('heading',name='Quotations · module detail',exact=True)).to_be_visible()
    expect(page.get_by_role('region',name='Ranked successful feature actions')).to_contain_text('Save Draft')
    for width in [1440,390,360]:
        page.set_viewport_size({'width':width,'height':1000})
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth'),f'Module overflow {width}'
        page.screenshot(path=str(output/f'module-{width}.png'),full_page=True,animations='disabled')
        if width==390: page.locator('section').filter(has=page.get_by_role('heading',name=re.compile(r'^Quotations . module detail$'))).screenshot(path=str(output/'module-card-390.png'))
    page.get_by_label('Device',exact=True).select_option('mobile')
    page.get_by_role('button',name='Apply filters',exact=True).click()
    expect(page.get_by_text('No activity recorded for these filters',exact=True)).to_be_visible()
    page.get_by_label('Device',exact=True).select_option('')
    page.get_by_role('button',name='Apply filters',exact=True).click()
    expect(page.get_by_role('region',name='Ranked successful feature actions')).to_contain_text('Save Draft')
    # Exercise recoverable failure without substituting fabricated report data.
    page.route('**/application-analytics/behavior/**',lambda route:route.abort())
    page.get_by_role('button',name='Refresh reports',exact=True).click()
    expect(page.get_by_text('Behaviour reports could not be loaded. Check your filters and try again.',exact=True)).to_be_visible()
    page.unroute('**/application-analytics/behavior/**')
    page.get_by_role('button',name='Retry behaviour reports',exact=True).click()
    expect(page.get_by_role('heading',name='Quotations · module detail',exact=True)).to_be_visible()
    # Definitions and native controls remain keyboard operable with visible focus.
    page.get_by_label('Device',exact=True).focus()
    assert page.get_by_label('Device',exact=True).evaluate("el=>getComputedStyle(el).outlineStyle!=='none'")
    assert not errors,errors
    result={'status':'PASS','actual_csv_download':True,'selected_session_timeline':True,'module_detail_url':True,'device_empty_state':True,'behavior_error_retry':True,'responsive_widths':[1440,768,430,390,360],'browser_errors':errors}
    (output/'ui-result.json').write_text(json.dumps(result,indent=2))
    print(json.dumps(result,indent=2))
    browser.close()
