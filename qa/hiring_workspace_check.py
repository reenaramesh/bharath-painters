"""Contractor hiring workspace navigation on real isolated Django APIs."""
import importlib.util
import json
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'output/hiring-workspace'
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
from accounts.models import PainterContact

spec = importlib.util.spec_from_file_location('browser_helpers', ROOT / 'qa/application_audit_browser_workflows.py')
helpers = importlib.util.module_from_spec(spec)
spec.loader.exec_module(helpers)
helpers.OUT = OUT
expect.set_options(timeout=20000)


class HiringWorkspaceTests(WorkflowFixtures, LiveServerTestCase):
    frontend = 'http://127.0.0.1:5187'
    host = '127.0.0.1'
    make_context = helpers.RealBrowserWorkflowTests.make_context
    login = helpers.RealBrowserWorkflowTests.login

    def setUp(self):
        WorkflowFixtures.setUp(self)
        self.contact = PainterContact.objects.create(contractor=self.contractor, name='Hiring QA painter', mobile='9011907998', remarks='Isolated navigation fixture')

    def capture(self, page, result, section):
        for width in (360, 390, 430, 768, 1440):
            page.set_viewport_size({'width': width, 'height': 1000})
            navigation = page.get_by_role('navigation', name='Jobs & Applications sections', exact=True)
            expect(navigation.locator('[aria-current="page"]')).to_be_in_viewport()
            self.assertLessEqual(page.evaluate('document.documentElement.scrollWidth'), width + 1)
            path = OUT / f'{section}-{width}.png'
            page.screenshot(path=str(path), full_page=True, animations='disabled')
            result['screenshots'].append(path.name)

    def test_all_sections_share_one_contractor_entry(self):
        result = {'api': [], 'payment_requests': [], 'blocked_external': [], 'page_errors': [], 'screenshots': [], 'status': 'running'}
        with sync_playwright() as p:
            browser = p.chromium.launch()
            context = self.make_context(browser, result)
            page = context.new_page()
            page.on('pageerror', lambda error: result['page_errors'].append(str(error)))
            try:
                self.login(page, self.contractor)
                page.set_viewport_size({'width': 1440, 'height': 1000})
                page.goto(self.frontend + '/jobs')
                page.wait_for_load_state('networkidle')
                expect(page.get_by_role('heading', name='Jobs & Applications', exact=True)).to_be_visible()
                sidebar = page.get_by_role('navigation', name='Main navigation', exact=True)
                group = sidebar.locator('section').filter(has=page.get_by_role('button', name='Hiring & Network', exact=True))
                expect(group.get_by_role('link')).to_have_count(1)
                expect(group.get_by_role('link', name='Jobs & Applications', exact=True)).to_have_attribute('aria-current', 'page')
                page.evaluate("window.hiringSidebar=document.querySelector('#workspace-navigation')")
                self.capture(page, result, 'jobs')
                # Existing job-posting form remains available inside the module.
                page.get_by_role('button', name='Post requirement', exact=True).first.click()
                expect(page.get_by_role('dialog')).to_be_visible()
                page.keyboard.press('Escape')
                expect(page.get_by_role('dialog')).to_have_count(0)
                sections = [
                    ('Applications & Invitations', '/job-activity', 'applications', 'Applications & Invitations'),
                    ('Bookings & Requests', '/applicator-bookings', 'bookings', 'Bookings & Requests'),
                    ('Painter Contacts', '/painter-contacts', 'contacts', 'Painters'),
                    ('Contacts & Referrals', '/applicator-team', 'referrals', 'Contacts & Referrals'),
                    ('Jobs', '/jobs', 'jobs-return', 'Jobs & Applications'),
                ]
                for label, route, name, heading in sections:
                    navigation = page.get_by_role('navigation', name='Jobs & Applications sections', exact=True)
                    navigation.get_by_role('link', name=label, exact=True).click()
                    page.wait_for_url('**' + route)
                    page.wait_for_load_state('networkidle')
                    expect(page.get_by_role('heading', name=heading, exact=True)).to_be_visible()
                    self.assertTrue(page.evaluate("window.hiringSidebar===document.querySelector('#workspace-navigation')"))
                    expect(sidebar.get_by_role('link', name='Jobs & Applications', exact=True)).to_have_attribute('aria-current', 'page')
                    expect(page.get_by_role('navigation', name='Jobs & Applications sections', exact=True).get_by_role('link', name=label, exact=True)).to_have_attribute('aria-current', 'page')
                    self.capture(page, result, name)
                    if name == 'contacts':
                        page.get_by_role('link', name='Hiring QA painter', exact=True).click()
                        page.wait_for_url('**/painters/contacts/*')
                        page.wait_for_load_state('networkidle')
                        expect(page.get_by_role('heading', name='Hiring QA painter', exact=True)).to_be_visible()
                        expect(page.get_by_role('navigation', name='Jobs & Applications sections', exact=True).get_by_role('link', name='Painter Contacts', exact=True)).to_have_attribute('aria-current', 'page')
                        self.capture(page, result, 'contact-detail')
                page.get_by_role('navigation', name='Work network', exact=True).get_by_role('link', name='Applicator availability').click()
                page.wait_for_url('**/painter-seeking')
                page.wait_for_load_state('networkidle')
                expect(page.get_by_role('heading', name='Paint Applicators seeking work', exact=True)).to_be_visible()
                self.capture(page, result, 'available-painters')
                expect(page.get_by_role('navigation', name='Jobs & Applications sections', exact=True).get_by_role('link', name='Jobs', exact=True)).to_have_attribute('aria-current', 'page')
                self.assertEqual(result['page_errors'], [])
                self.assertEqual([r for r in result['api'] if r['status'] >= 400], [])
                result['status'] = 'passed'
            except BaseException:
                result['status'] = 'failed'
                page.screenshot(path=str(OUT / 'failure.png'), full_page=True)
                (OUT / 'failure-dom.txt').write_text(page.locator('body').inner_text(), encoding='utf-8')
                raise
            finally:
                (OUT / 'browser-result.json').write_text(json.dumps(result, indent=2), encoding='utf-8')
                context.close()
                browser.close()


if __name__ == '__main__':
    raise SystemExit(helpers.run())
