"""Responsive contractor workspaces against isolated real Django APIs."""
import importlib.util
import json
import os
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'output/compact-workspaces'
OUT.mkdir(parents=True,exist_ok=True)
connection=json.loads((ROOT/'output/application-audit/postgres-connection.json').read_text())
assert str(connection['port'])=='62691'
os.environ['DATABASE_URL']=connection['url']
os.environ['DJANGO_SETTINGS_MODULE']='config.settings'
sys.path.insert(0,str(ROOT/'backend'))
import django
django.setup()
from django.test import LiveServerTestCase
from playwright.sync_api import sync_playwright, expect
from qa.application_audit_workflows import WorkflowFixtures
from call_inbox.models import CallInboxEvent
from django.utils import timezone
from jobs.models import WorkScheduleAuthorization

spec=importlib.util.spec_from_file_location('browser_helpers',ROOT/'qa/application_audit_browser_workflows.py')
helpers=importlib.util.module_from_spec(spec);spec.loader.exec_module(helpers)
helpers.OUT=OUT
expect.set_options(timeout=60000)

class CompactWorkspaceTests(WorkflowFixtures,LiveServerTestCase):
    frontend='http://127.0.0.1:5187'
    host='127.0.0.1'
    make_context=helpers.RealBrowserWorkflowTests.make_context

    def setUp(self):
        WorkflowFixtures.setUp(self)
        self.create_accepted_project()
        self.create_confirmed_schedule()
        WorkScheduleAuthorization.objects.update_or_create(schedule=self.schedule,defaults={'mode':'CONTRACTOR','authorized_by':self.contractor,'authorized_at':timezone.now()})
        CallInboxEvent.objects.create(contractor=self.contractor,phone_number='9011700020',normalized_mobile='9011700020',caller_name='New caller',occurred_at=timezone.now(),call_status='MISSED',idempotency_key='compact-ui-check')

    def capture(self,page,result,name):
        self.assertLessEqual(page.evaluate('document.documentElement.scrollWidth'),page.viewport_size['width']+1)
        path=OUT/f'{name}-{page.viewport_size["width"]}.png'
        page.screenshot(path=str(path),full_page=True,animations='disabled')
        result['screenshots'].append(path.name)

    def test_compact_schedules_dashboard_and_tabs(self):
        result={'api':[],'payment_requests':[],'blocked_external':[],'page_errors':[],'screenshots':[],'status':'running'}
        with sync_playwright() as p:
            browser=p.chromium.launch();context=self.make_context(browser,result);page=context.new_page()
            page.set_default_timeout(60000)
            page.on('pageerror',lambda error:result['page_errors'].append(str(error)))
            try:
                page.goto(self.frontend+'/login',wait_until='domcontentloaded')
                page.locator('input[type="text"]').first.fill(self.contractor.mobile)
                page.locator('input[type="password"]').fill('test-pass')
                page.get_by_role('button',name='Sign in',exact=True).click()
                page.wait_for_url('**/dashboard')
                expect(page.get_by_role('heading',name='Today & upcoming',exact=True)).to_be_visible()
                print('Dashboard loaded with real API data',flush=True)
                expect(page.get_by_role('heading',name='Lead pipeline',exact=True)).to_have_count(0)
                for width in (360,390,430,768,1440):
                    page.set_viewport_size({'width':width,'height':900});self.capture(page,result,'dashboard')
                page.goto(self.frontend+'/work-schedules',wait_until='domcontentloaded')
                print('Checking contractor-authorized schedule',flush=True)
                expect(page.get_by_role('button',name='Manage painters',exact=True)).to_have_count(1)
                expect(page.get_by_text('Contractor-authorized',exact=True)).to_be_visible()
                expect(page.get_by_role('button',name='Assign Paint Applicators',exact=True)).to_have_count(0)
                expect(page.get_by_role('button',name='Request advance',exact=True)).to_have_count(0)
                for width in (360,390,430,768,1440):
                    page.set_viewport_size({'width':width,'height':900});self.capture(page,result,'schedules')
                page.get_by_role('button',name='Manage painters',exact=True).click()
                expect(page.get_by_role('dialog')).to_be_visible()
                page.keyboard.press('Escape')
                expect(page.get_by_role('dialog')).to_have_count(0)
                page.get_by_role('button',name='View details',exact=True).click()
                expect(page.get_by_role('button',name='Request advance',exact=True)).to_be_visible()
                expect(page.get_by_role('button',name='Payment received directly',exact=True)).to_be_visible()
                self.capture(page,result,'schedule-details')
                page.set_viewport_size({'width':390,'height':700})
                page.evaluate('window.scrollTo(0, document.body.scrollHeight)')
                nav=page.get_by_role('navigation',name='Schedule workspace',exact=True)
                self.assertAlmostEqual(nav.bounding_box()['y'],page.locator('.bp-topbar').bounding_box()['height'],delta=3)
                self.capture(page,result,'schedule-sticky')
                print('Sticky schedule navigation checked',flush=True)
                page.evaluate('window.scrollTo(0,0)')
                page.get_by_role('navigation',name='Schedule workspace',exact=True).get_by_role('link',name='Change work dates',exact=True).click()
                expect(page.get_by_role('heading',name='Change work dates',exact=True)).to_be_visible()
                expect(page.get_by_text('Schedules could not be loaded.',exact=True)).to_have_count(0)
                expect(page.get_by_role('navigation',name='Schedule workspace',exact=True).locator('[aria-current="page"]')).to_have_text('Change work dates')
                for width in (360,390,430,768,1440):
                    page.set_viewport_size({'width':width,'height':900});self.capture(page,result,'reschedules')
                page.get_by_role('button',name='Change dates',exact=True).click()
                expect(page.get_by_role('dialog')).to_be_visible();page.keyboard.press('Escape')
                for route in ('/completed-work','/jobs'):
                    print('Checking workspace',route,flush=True)
                    page.goto(self.frontend+route,wait_until='domcontentloaded')
                    expect(page.locator('main .bp-workspace-tabs').first).to_be_visible()
                    page.set_viewport_size({'width':390,'height':900});self.capture(page,result,route.strip('/'))
                self.assertEqual(result['page_errors'],[])
                self.assertEqual([row for row in result['api'] if row.get('status',0)>=400],[])
                result['status']='passed'
            except Exception:
                result['status']='failed';page.screenshot(path=str(OUT/'browser-failure.png'),full_page=True)
                (OUT/'browser-failure-dom.txt').write_text(page.locator('body').inner_text(),encoding='utf-8');raise
            finally:
                (OUT/'browser-result.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
                context.close();browser.close()

if __name__=='__main__':
    raise SystemExit(helpers.run())
