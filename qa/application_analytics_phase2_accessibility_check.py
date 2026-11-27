"""Scoped automated accessibility and keyboard checks on the real analytics UI."""
import json
from pathlib import Path
from playwright.sync_api import sync_playwright
from application_analytics_phase2_check import login, BASE, FIXTURE

root=Path(__file__).resolve().parents[1]
fixture=json.loads(FIXTURE.read_text())
results=[]
with sync_playwright() as runner:
    browser=runner.chromium.launch()
    page=browser.new_page(viewport={'width':1440,'height':1000})
    login(page,fixture['accounts']['admin'],fixture)
    page.goto(BASE+'/application-analytics/modules/quotations')
    page.get_by_role('heading',name='Quotations \u00b7 module detail',exact=True).wait_for()
    page.add_script_tag(url='https://cdn.jsdelivr.net/npm/axe-core@4.10.3/axe.min.js')
    for width in [1440,390]:
        page.set_viewport_size({'width':width,'height':1000})
        result=page.evaluate("async()=>{const r=await axe.run(document.querySelector('.application-analytics'));return r.violations.map(v=>({id:v.id,impact:v.impact,help:v.help,nodes:v.nodes.map(n=>n.target)}));}")
        results.append({'width':width,'violations':result})
        assert not [violation for violation in result if violation['impact'] in ['critical','serious']],result
    page.get_by_role('navigation',name='Analytics sections').get_by_role('button',name='Journey exploration',exact=True).click()
    page.get_by_role('heading',name='Journey exploration',exact=True).wait_for()
    journey=page.evaluate("async()=>{const r=await axe.run(document.querySelector('.application-analytics'));return r.violations.map(v=>({id:v.id,impact:v.impact,help:v.help,nodes:v.nodes.map(n=>n.target)}));}")
    results.append({'section':'Journey exploration','width':390,'violations':journey})
    assert not journey,journey
    page.get_by_label('Period',exact=True).focus()
    checked=[]
    for _ in range(25):
        page.keyboard.press('Tab')
        focused=page.evaluate("()=>{const e=document.activeElement;if(!e.closest('.application-analytics'))return null;const s=getComputedStyle(e),label=e.closest('label');return {tag:e.tagName,html:e.outerHTML.slice(0,500),visibleFocus:e.matches(':focus-visible'),outline:s.outlineStyle,shadow:s.boxShadow,labelOutline:label?getComputedStyle(label).outlineStyle:'none'};}")
        if focused:
            checked.append(focused)
            assert focused['outline']!='none' or focused['shadow']!='none' or focused['labelOutline']!='none',focused
    assert checked
    output={'status':'PASS','scope':'Application Analytics module detail','axe_version':'4.10.3','results':results,'keyboard_controls_checked':len(checked),'manual_screen_reader_check':'Not performed'}
    (root/'qa/application-analytics-phase2/accessibility-result.json').write_text(json.dumps(output,indent=2))
    print(json.dumps(output,indent=2))
    browser.close()
