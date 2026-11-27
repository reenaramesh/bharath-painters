"""Contractor hiring workspace navigation on real isolated Django APIs."""
import importlib.util
import json
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'output/workspace-refinements'
OUT.mkdir(parents=True, exist_ok=True)
connection = json.loads((ROOT / 'output/application-audit/postgres-connection.json').read_text())
assert str(connection['port']) == '62691'
os.environ['DATABASE_URL'] = connection['url']
os.environ['DJANGO_SETTINGS_MODULE'] = 'config.settings'
sys.path.insert(0, str(ROOT / 'backend'))
import django
django.setup()
from django.test import LiveServerTestCase
from playwright.sync_api import sync_playwright, expect
from qa.application_audit_workflows import WorkflowFixtures
from jobs.models import WorkSchedule
from quotations.models import ActivityLog

spec = importlib.util.spec_from_file_location('browser_helpers', ROOT / 'qa/application_audit_browser_workflows.py')
helpers = importlib.util.module_from_spec(spec)
spec.loader.exec_module(helpers)
helpers.OUT = OUT
expect.set_options(timeout=20000)


class SchedulingRefinementTests(WorkflowFixtures, LiveServerTestCase):
    frontend = 'http://127.0.0.1:5187'
    host = '127.0.0.1'
    make_context = helpers.RealBrowserWorkflowTests.make_context
    login = helpers.RealBrowserWorkflowTests.login

    def setUp(self):
        WorkflowFixtures.setUp(self)
        self.create_accepted_project()
        self.quotation.status = 'SENT'
        self.quotation.save(update_fields=['status'])

    def test_direct_scheduling_and_linked_signup(self):
        result = {'api': [], 'payment_requests': [], 'blocked_external': [], 'page_errors': [], 'screenshots': [], 'status': 'running'}
        with sync_playwright() as p:
            browser = p.chromium.launch()
            context = self.make_context(browser, result)
            page = context.new_page()
            page.on('pageerror', lambda error: result['page_errors'].append(str(error)))
            try:
                self.login(page, self.contractor)
                page.goto(self.frontend + '/work-schedules')
                expect(page.get_by_role('heading', name='Work schedules', exact=True)).to_be_visible()
                page.get_by_role('button', name='Schedule quotation', exact=True).click()
                dialog = page.get_by_role('dialog')
                expect(dialog.get_by_label('Scheduling method')).to_have_value('PORTAL')
                dialog.get_by_label('Scheduling method').select_option('CONTRACTOR')
                dialog.get_by_role('combobox').nth(1).select_option(str(self.quotation.pk))
                for width in (320,390,768,1440):
                    page.set_viewport_size({'width': width, 'height': 950})
                    expect(dialog.get_by_role('button', name='Authorize work dates', exact=True)).to_be_visible()
                    self.assertLessEqual(page.evaluate('document.documentElement.scrollWidth'),width+1)
                    path=OUT/f'schedule-authorize-{width}.png'
                    page.screenshot(path=str(path),full_page=True)
                    result['screenshots'].append(path.name)
                with page.expect_response(lambda r:r.request.method=='POST' and r.url.endswith('/jobs/work-schedules/')) as response:
                    dialog.get_by_role('button', name='Authorize work dates', exact=True).click()
                self.assertEqual(response.value.status,201)
                expect(dialog).to_have_count(0)
                expect(page.get_by_text('Contractor-authorized',exact=True).last).to_be_visible()
                def evidence():
                    item=WorkSchedule.objects.get(quotation_id=self.quotation.pk)
                    return item.customer_accepted,item.status,item.quotation.status,item.date_authorization.mode,ActivityLog.objects.filter(module='Work schedules',object_id=str(item.pk)).count()
                self.assertEqual(helpers.db_read(evidence),(False,'CONFIRMED','SENT','CONTRACTOR',1))
                page.goto(self.frontend + '/work-reschedules')
                expect(page.get_by_role('heading',name='Reschedule work',exact=True)).to_be_visible()
                page.get_by_role('button',name='Change dates',exact=True).last.click()
                dialog=page.get_by_role('dialog')
                expect(dialog.get_by_label('Scheduling method')).to_have_value('CONTRACTOR')
                expect(dialog.get_by_role('button',name='Authorize revised dates',exact=True)).to_be_visible()
                page.keyboard.press('Escape')
                public=self.make_context(browser,result)
                try:
                    signup=public.new_page()
                    signup.on('pageerror',lambda error:result['page_errors'].append(str(error)))
                    for route in ('/register?role=CONTRACTOR','/register?role=PAINTER','/customer-register'):
                        signup.goto(self.frontend+route)
                        if route.endswith('PAINTER'):
                            signup.get_by_role('button',name='Employee',exact=True).click()
                        expect(signup.get_by_role('link',name='Terms of Use',exact=True)).to_be_visible()
                        expect(signup.get_by_role('checkbox')).to_have_count(0)
                        signup.get_by_role('link',name='Terms of Use',exact=True).click()
                        expect(signup.get_by_role('dialog')).to_be_visible()
                        signup.keyboard.press('Escape')
                        expect(signup.get_by_role('dialog')).to_have_count(0)
                        for width in (360,1440):
                            signup.set_viewport_size({'width':width,'height':950})
                            self.assertLessEqual(signup.evaluate('document.documentElement.scrollWidth'),width+1)
                            path=OUT/f'signup-{route.split("?")[0].strip("/")}-{route.split("=")[-1]}-{width}.png'
                            signup.screenshot(path=str(path),full_page=True)
                            result['screenshots'].append(path.name)
                finally:
                    public.close()
                self.assertEqual(result['page_errors'],[])
                result['status']='passed'
            except Exception:
                result['status']='failed'
                page.screenshot(path=str(OUT/'schedule-failure.png'),full_page=True)
                (OUT/'schedule-failure-dom.txt').write_text(page.locator('body').inner_text(),encoding='utf-8')
                raise
            finally:
                (OUT/'schedule-browser-result.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
                context.close()
                browser.close()

if __name__ == '__main__':
    raise SystemExit(helpers.run())
