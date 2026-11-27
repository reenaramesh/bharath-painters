"""Contractor hiring workspace navigation on real isolated Django APIs."""
import importlib.util
import json
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'output/quotation-refinements'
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
expect.set_options(timeout=60000)



from quotations.test_grouped_specifications import GroupedSpecificationTests
from quotations.models import Quotation
from accounts.models import ContractorProfile
from rest_framework.test import APIClient
from django.urls import reverse

class QuotationRefinementBrowserTests(LiveServerTestCase):
    frontend='http://127.0.0.1:5187'
    host='127.0.0.1'
    make_context=helpers.RealBrowserWorkflowTests.make_context
    def login(self,page,user):
        page.goto(self.frontend+'/login',wait_until='domcontentloaded')
        page.locator('input[type="text"]').first.fill(user.mobile)
        page.locator('input[type="password"]').fill('test-pass')
        page.get_by_role('button',name='Sign in',exact=True).click()
        page.wait_for_url('**/dashboard')
        expect(page.locator('.bp-topbar')).to_be_visible()
    item=GroupedSpecificationTests.item
    split=GroupedSpecificationTests.split

    def setUp(self):
        GroupedSpecificationTests.setUp(self)
        ContractorProfile.objects.create(user=self.contractor,company_name='Colourcraft Painting',owner_name='Quotation QA contractor')
        client=APIClient();client.force_authenticate(self.contractor)
        response=client.post(reverse('quotation-create'),{'customer':self.customer.pk,'property':self.property.pk,'measurement_record':self.measurement.pk,'quotation_type':'MEASUREMENT','rooms':[],'items':self.split(),'gst_mode':'NO_GST','gst_percentage':0},format='json')
        self.assertEqual(response.status_code,201,response.data)
        self.quotation=Quotation.objects.get(pk=response.data['id'])
        self.quotation.status='SENT';self.quotation.save(update_fields=['status'])

    def capture(self,page,result,name):
        self.assertLessEqual(page.evaluate('document.documentElement.scrollWidth'),page.viewport_size['width']+1)
        path=OUT/f'{name}-{page.viewport_size["width"]}.png'
        page.screenshot(path=str(path),full_page=True,animations='disabled')
        result['screenshots'].append(path.name)

    def test_versions_alignment_theme_and_single_language(self):
        result={'api':[],'payment_requests':[],'blocked_external':[],'page_errors':[],'screenshots':[],'status':'running'}
        with sync_playwright() as p:
            browser=p.chromium.launch();context=self.make_context(browser,result);page=context.new_page()
            page.set_default_timeout(60000)
            page.on('pageerror',lambda err:result['page_errors'].append(str(err)))
            try:
                page.goto(self.frontend+'/login')
                expect(page.locator('.signin-language select')).to_be_visible()
                expect(page.locator('select')).to_have_count(1)
                self.capture(page,result,'login')
                self.login(page,self.contractor)
                for route in ('/dashboard','/jobs','/work-schedules','/quotations','/settings'):
                    print('Checking route',route,flush=True)
                    page.goto(self.frontend+route,wait_until='domcontentloaded')
                    heading={'/dashboard':'Namaste, Colourcraft Painting','/jobs':'Jobs & Applications','/work-schedules':'Work schedules','/quotations':'Quotations','/settings':'Settings'}[route]
                    expect(page.get_by_role('heading',name=heading,exact=True)).to_be_visible()
                    expect(page.locator('.bp-topbar select')).to_have_count(1)
                    if route!='/settings': expect(page.locator('main').get_by_label('Language / Script',exact=True)).to_have_count(0)
                    if route in ('/dashboard','/jobs'):
                        for width in (360,390,430,768,1440):
                            page.set_viewport_size({'width':width,'height':1000});self.capture(page,result,route.strip('/'))
                page.goto(self.frontend+f'/quotations/{self.quotation.pk}')
                expect(page.get_by_role('link',name='Edit quotation',exact=True)).to_be_visible()
                for width in (360,390,430,768,1440):
                    page.set_viewport_size({'width':width,'height':1000})
                    self.assertEqual(page.locator('.quotation-contractor-contact').evaluate('el=>getComputedStyle(el).textAlign'),'left' if width<768 else 'right')
                    self.assertEqual(page.locator('.quotation-contractor-brand').evaluate('el=>getComputedStyle(el).flexDirection'),'row' if width<768 else 'row-reverse')
                    brand=page.locator('.quotation-contractor-brand').bounding_box()
                    logo=page.locator('.quotation-contractor-brand > :first-child').bounding_box()
                    self.assertAlmostEqual(logo['x'] if width<768 else logo['x']+logo['width'], brand['x'] if width<768 else brand['x']+brand['width'],delta=1)
                    self.capture(page,result,'quotation-sent')
                page.get_by_role('link',name='Edit quotation',exact=True).click()
                expect(page.get_by_role('heading',name='Edit quotation',exact=True)).to_be_visible()
                expect(page.get_by_role('button',name='Continue',exact=True)).to_be_visible()
                page.get_by_role('button',name='Continue',exact=True).click()
                page.get_by_role('button',name='Continue',exact=True).click()
                expect(page.get_by_label('Notes',exact=True)).to_be_visible()
                page.get_by_label('Notes',exact=True).fill('New private version from sent quotation')
                page.get_by_role('button',name='Preview quotation',exact=True).click()
                expect(page.get_by_role('dialog',name='Quotation preview',exact=True)).to_be_visible()
                page.get_by_role('button',name='Close quotation preview',exact=True).click()
                self.capture(page,result,'quotation-edit')
                with page.expect_response(lambda r:r.request.method=='POST' and r.url.endswith('/versions/')) as response:
                    page.get_by_role('button',name='Save new version',exact=True).click()
                self.assertEqual(response.value.status,201,response.value.text())
                data=response.value.json();expect(page.get_by_text('Quotation draft saved.',exact=True)).to_be_visible()
                self.assertNotEqual(data['id'],self.quotation.pk)
                def evidence():
                    source=Quotation.objects.get(pk=self.quotation.pk);new=Quotation.objects.get(pk=data['id'])
                    return source.status,source.notes,new.version_number,new.status,new.items.count(),new.items.first().specification_details['kind']
                self.assertEqual(helpers.db_read(evidence),('SENT','',2,'DRAFT',2,'group'))
                self.capture(page,result,'quotation-version-saved')
                page.get_by_role('link',name='Edit quotation',exact=True).click()
                expect(page.get_by_role('heading',name='Edit quotation',exact=True)).to_be_visible()
                expect(page.get_by_role('button',name='Continue',exact=True)).to_be_visible()
                page.get_by_role('button',name='Continue',exact=True).click();page.get_by_role('button',name='Continue',exact=True).click()
                page.get_by_label('Notes',exact=True).fill('Second saved edit creates third version')
                with page.expect_response(lambda r:r.request.method=='POST' and r.url.endswith('/versions/')) as second:
                    page.get_by_role('button',name='Save new version',exact=True).click()
                self.assertEqual(second.value.status,201,second.value.text());self.assertEqual(second.value.json()['version_number'],3)
                self.assertEqual(result['page_errors'],[])
                result['status']='passed'
            except Exception:
                result['status']='failed';page.screenshot(path=str(OUT/'browser-failure.png'),full_page=True)
                (OUT/'browser-failure-dom.txt').write_text(page.locator('body').inner_text(),encoding='utf-8');raise
            finally:
                (OUT/'browser-result.json').write_text(json.dumps(result,indent=2),encoding='utf-8');context.close();browser.close()

if __name__=='__main__':
    if os.environ.get('BHARATH_QA_EXISTING_FRONTEND') == '5174':
        import argparse
        QuotationRefinementBrowserTests.frontend = 'http://127.0.0.1:5174'
        spec = importlib.util.spec_from_file_location('audit_runner', ROOT/'qa/application_audit_run.py')
        runner = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(runner)
        raise SystemExit(runner.backend_tests(argparse.Namespace(name='browser_workflows', normal_hashing=False, labels=['__main__.QuotationRefinementBrowserTests'], verbosity=2, keepdb=True)))
    raise SystemExit(helpers.run())
