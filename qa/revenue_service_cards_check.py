"""Real API revenue chart and catalogue service-card browser check."""
import importlib.util
import json
from pathlib import Path
from playwright.sync_api import sync_playwright,expect

ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('compact_workspaces',ROOT/'qa/compact_workspaces_check.py')
base=importlib.util.module_from_spec(spec);spec.loader.exec_module(base)
OUT=ROOT/'output/revenue-service-cards';OUT.mkdir(parents=True,exist_ok=True)
base.OUT=OUT;base.helpers.OUT=OUT

class RevenueServiceCardsTests(base.CompactWorkspaceTests):
    def setUp(self):
        super().setUp()
        self.client.force_authenticate(self.contractor)
        response=self.client.post('/api/billing/contractor-revenue/receipts/',{'document_type':'QUOTATION','quotation':self.quotation.pk,'received_date':str(self.today),'amount':'100','payment_mode':'CASH','idempotency_key':'revenue-service-browser'},format='json')
        self.assertEqual(response.status_code,201,response.data)

    def test_revenue_and_service_cards(self):
        result={'api':[],'payment_requests':[],'blocked_external':[],'page_errors':[],'screenshots':[],'status':'running'}
        with sync_playwright() as p:
            browser=p.chromium.launch();context=self.make_context(browser,result);page=context.new_page();page.set_default_timeout(60000)
            page.on('pageerror',lambda error:result['page_errors'].append(str(error)))
            try:
                page.goto(self.frontend+'/login',wait_until='domcontentloaded')
                page.locator('input[type="text"]').first.fill(self.contractor.mobile)
                page.locator('input[type="password"]').fill('test-pass');page.get_by_role('button',name='Sign in',exact=True).click();page.wait_for_url('**/dashboard')
                expect(page.locator('.dashboard-revenue-total')).to_have_text('₹100')
                expect(page.get_by_role('list',name=f'Monthly collections in {self.today.year}').get_by_role('listitem')).to_have_count(12)
                month=self.today.strftime('%b')
                expect(page.get_by_role('listitem',name=f'{month}: ₹100.00',exact=True)).to_be_visible()
                for width in (360,390,430,768,1440):
                    page.set_viewport_size({'width':width,'height':900})
                    self.capture(page,result,'dashboard')
                    hint=page.locator('.bp-topbar input')
                    if hint.is_visible(): self.assertEqual(hint.evaluate('el=>getComputedStyle(el,"::placeholder").fontSize'),'11px' if width<768 else '12px')
                print('Chart totals and responsive dashboard passed',flush=True)
                page.get_by_role('link',name='Manage catalogue',exact=True).click()
                expect(page.get_by_role('heading',name='Service categories',exact=True)).to_be_visible()
                gallery=page.locator('.bp-service-gallery')
                gallery.get_by_role('button',name='Painting',exact=True).click()
                expect(gallery.get_by_role('button',name='Painting',exact=True)).to_have_attribute('aria-pressed','true')
                expect(page.get_by_test_id('section-select')).to_have_value('categories')
                search=page.locator('.master-data-card input[placeholder^="Search"]')
                expect(search).to_have_value('Painting')
                gallery.get_by_role('button',name='View all',exact=True).click();expect(search).to_have_value('')
                expect(page.locator('.master-data-card')).to_contain_text('Audit Painting')
                for width in (360,390,430,768,1440):
                    page.set_viewport_size({'width':width,'height':900});self.capture(page,result,'service-master')
                    self.assertEqual(search.evaluate('el=>getComputedStyle(el,"::placeholder").fontSize'),'11px' if width<768 else '12px')
                    if width<768:
                        title=page.locator('.master-data-card > header h2').bounding_box()
                        action=page.locator('.master-data-actions button').first.bounding_box()
                        self.assertGreaterEqual(action['y'],title['y']+title['height'])
                        self.assertGreaterEqual(action['height'],44)
                print('Service gallery filtering and reset passed',flush=True)
                self.assertEqual(result['page_errors'],[])
                self.assertEqual([row for row in result['api'] if row.get('status',0)>=400],[])
                result['status']='passed'
            except Exception:
                result['status']='failed';page.screenshot(path=str(OUT/'browser-failure.png'),full_page=True)
                (OUT/'browser-failure-dom.txt').write_text(page.locator('body').inner_text(),encoding='utf-8');raise
            finally:
                (OUT/'browser-result.json').write_text(json.dumps(result,indent=2),encoding='utf-8');context.close();browser.close()

if __name__=='__main__':
    raise SystemExit(base.helpers.run())
