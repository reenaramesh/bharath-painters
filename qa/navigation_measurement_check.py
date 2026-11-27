"""Real sidebar navigation regression using owned Vite and disposable Django DB."""
import importlib.util
import json
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'output/navigation-measurement'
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
spec = importlib.util.spec_from_file_location('browser_helpers', ROOT / 'qa/application_audit_browser_workflows.py')
helpers = importlib.util.module_from_spec(spec)
spec.loader.exec_module(helpers)
helpers.OUT = OUT
expect.set_options(timeout=20000)

class NavigationTests(WorkflowFixtures, LiveServerTestCase):
    frontend = 'http://127.0.0.1:5187'
    host = '127.0.0.1'
    make_context = helpers.RealBrowserWorkflowTests.make_context
    login = helpers.RealBrowserWorkflowTests.login
    def test_sidebar_stays_mounted_and_search_is_white(self):
        result={'api':[], 'payment_requests':[], 'blocked_external':[], 'page_errors':[], 'screenshots':[], 'status':'running'}
        with sync_playwright() as p:
            browser=p.chromium.launch()
            context=self.make_context(browser,result)
            page=context.new_page()
            page.on('pageerror',lambda e:result['page_errors'].append(str(e)))
            try:
                self.login(page,self.contractor)
                page.set_viewport_size({'width':1440,'height':900})
                page.goto(self.frontend+'/in-house-applicators')
                page.wait_for_load_state('networkidle')
                nav=page.get_by_role('navigation',name='Main navigation',exact=True)
                active=nav.get_by_role('link',name='Employees & Attendance',exact=True)
                expect(active).to_have_attribute('aria-current','page')
                expect(active).to_be_in_viewport()
                page.screenshot(path=str(OUT/'sidebar-baseline-1440.png'),full_page=True)
                page.evaluate("window.originalSidebar=document.querySelector('#workspace-navigation');window.originalNav=document.querySelector('#workspace-menu-results')")
                # Same group route change must preserve exact menu scroll and DOM identity.
                nav.get_by_role('link',name='Jobs & Applications',exact=True).scroll_into_view_if_needed()
                before=nav.evaluate('e=>e.scrollTop')
                nav.get_by_role('link',name='Jobs & Applications',exact=True).click()
                page.wait_for_url('**/jobs')
                page.wait_for_load_state('networkidle')
                self.assertTrue(page.evaluate("window.originalSidebar===document.querySelector('#workspace-navigation') && window.originalSidebar.isConnected"),'Sidebar remounted during ordinary navigation')
                self.assertLessEqual(abs(nav.evaluate('e=>e.scrollTop')-before),2)
                search=page.get_by_role('searchbox',name='Search menu',exact=True)
                search.fill('properties')
                self.assertEqual(search.evaluate('e=>getComputedStyle(e).color'),'rgb(255, 255, 255)')
                self.assertEqual(search.evaluate('e=>getComputedStyle(e).webkitTextFillColor'),'rgb(255, 255, 255)')
                nav.get_by_role('link',name='Properties',exact=True).click()
                page.wait_for_url('**/properties')
                page.wait_for_load_state('networkidle')
                expect(search).to_have_value('properties')
                self.assertTrue(page.evaluate("window.originalNav===document.querySelector('#workspace-menu-results')"))
                page.get_by_role('button',name='Clear menu search',exact=True).click()
                expect(nav.get_by_role('link',name='Properties',exact=True)).to_have_attribute('aria-current','page')
                for width in (360,390,430,768,1440):
                    page.set_viewport_size({'width':width,'height':900})
                    if width<1024:
                        page.get_by_role('button',name='Open navigation',exact=True).click()
                    search.fill('properties')
                    self.assertEqual(search.evaluate('e=>getComputedStyle(e).color'),'rgb(255, 255, 255)')
                    self.assertLessEqual(page.evaluate('document.documentElement.scrollWidth'),width+1)
                    path=OUT/f'sidebar-search-{width}.png'
                    page.screenshot(path=str(path),full_page=True)
                    result['screenshots'].append(path.name)
                    page.get_by_role('button',name='Clear menu search',exact=True).click()
                    if width<1024:
                        page.get_by_role('dialog',name='Workspace navigation',exact=True).get_by_role('button',name='Close navigation',exact=True).click()
                self.assertEqual(result['page_errors'],[])
                self.assertEqual([r for r in result['api'] if r['status']>=400],[])
                result['status']='passed'
            except BaseException:
                result['status']='failed'
                page.screenshot(path=str(OUT/'navigation-failure.png'),full_page=True)
                (OUT/'navigation-failure-dom.txt').write_text(page.locator('body').inner_text(),encoding='utf-8')
                raise
            finally:
                (OUT/'navigation-result.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
                context.close()
                browser.close()
if __name__=='__main__':
    raise SystemExit(helpers.run())
