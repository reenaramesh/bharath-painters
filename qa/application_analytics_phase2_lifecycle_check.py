"""Additional real foreground journeys: abandon a draft and mobile attendance view."""
import json
from pathlib import Path
import time
from playwright.sync_api import sync_playwright
from application_analytics_phase2_check import login, BASE, FIXTURE, timeline

root=Path(__file__).resolve().parents[1]
fixture=json.loads(FIXTURE.read_text())
output=root/'qa/application-analytics-phase2'
with sync_playwright() as runner:
    browser=runner.chromium.launch()
    admin=browser.new_page(viewport={'width':1440,'height':1000})
    login(admin,fixture['accounts']['admin'],fixture)
    contractor=browser.new_page(viewport={'width':1440,'height':1000})
    login(contractor,fixture['accounts']['contractor'],fixture)
    contractor.goto(BASE+'/quotations/new')
    contractor.get_by_role('button',name='Continue',exact=True).wait_for()
    contractor.get_by_role('link',name='Dashboard',exact=True).first.click()
    contractor.wait_for_url('**/dashboard')
    with contractor.expect_response(lambda response:'/application-analytics/events/' in response.url and response.status==201):
        contractor.get_by_role('button',name='Logout',exact=True).click()
    contractor.wait_for_url('**/login')
    mobile=browser.new_page(viewport={'width':390,'height':844})
    login(mobile,fixture['accounts']['employee'],fixture)
    mobile.goto(BASE+'/in-house-applicators')
    mobile.get_by_role('button',name='Mark Present',exact=True).wait_for()
    deadline=time.monotonic()+45
    while True:
        rows,data=timeline(admin,fixture['accounts']['employee']['id'],{'device':'mobile','module':'employees'})
        mobile_actions=[event for event in rows if event['kind']=='feature_action' and event['action']=='attendance_opened']
        if mobile_actions: break
        assert time.monotonic()<deadline,'Mobile attendance event missing'
        mobile.wait_for_function('new Promise(resolve=>requestAnimationFrame(()=>resolve(true)))')
        time.sleep(1)
    rows,_=timeline(admin,fixture['accounts']['contractor']['id'])
    abandoned=[row for row in rows if row['kind']=='workflow_abandoned' and row['action']=='draft_saved']
    ended=[row for row in rows if row['kind']=='session_ended' and row['reason']=='logout']
    assert abandoned and ended
    assert {row['session_id'] for row in abandoned}&{row['session_id'] for row in ended}
    result={'status':'PASS','real_unsaved_draft_abandonment':True,'real_logout_end':True,'mobile_attendance_view':True,'mobile_sessions':len(data['sessions']),'abandoned_attempts':len(abandoned),'logout_events':len(ended)}
    (output/'lifecycle-result.json').write_text(json.dumps(result,indent=2))
    print(json.dumps(result,indent=2))
    browser.close()
