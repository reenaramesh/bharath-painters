"""Computed shared-style checks; no service, API or database access.

Run backend/.qa-venv/Scripts/python.exe qa/shared_style_check.py.
The integration browser audit separately exercises the actual app screens.
"""
from pathlib import Path
import unittest

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
CSS = ["index.css", "components/dashboard-shortcuts.css", "components/floating-quick-actions.css", "components/employee-workspace.css", "components/sidebar.css", "pages/contractor-dashboard.css", "pages/customer-dashboard.css", "styles/application-ui.css", "styles/reference-theme.css"]


class SharedStyleTests(unittest.TestCase):
    def setUp(self):
        self.playwright = sync_playwright().start()
        self.browser = self.playwright.chromium.launch(headless=True)
        self.page = self.browser.new_page(viewport={"width": 390, "height": 844}, reduced_motion="reduce")
        styles = "\n".join((ROOT / "frontend/src" / path).read_text(encoding="utf-8").replace('@import "tailwindcss";', '') for path in CSS)
        self.page.set_content("<style>" + styles + "</style>" + '''
          <div class="bp-ui minimia-shell contractor-shell">
            <div class="ws-nav-search"><input class="bp-ui-control" value="Menu search"></div>
            <main><p id="body-copy">Readable body copy</p><small class="bp-stat-hint" id="caption">Small caption</small>
              <header class="bp-page-header"><h1>Workspace heading</h1></header>
              <h2 class="bp-ui-section-heading">Section heading</h2>
              <input class="bp-ui-control" aria-label="Mobile input">
              <div class="bp-dashboard-shortcuts"><a href="#" id="shortcut" class="bp-dashboard-shortcut"><span class="bp-shortcut-icon">A</span><span class="bp-shortcut-label">Shortcut</span></a></div>
              <nav class="contractor-service-grid"><a href="#" id="service">Service</a></nav>
              <div class="bp-floating-actions"><div class="bp-floating-actions-list"><a href="#" id="floating"><span class="bp-floating-action-label">Quick action</span><span class="bp-floating-action-icon">B</span></a></div></div>
              <div class="contractor-dashboard"><div class="contractor-tools-grid"><a href="#" id="tool"><span class="contractor-icon">C</span><span>Tool</span></a></div></div>
              <div class="customer-dashboard-page"><a href="#" id="customer" class="customer-quick-action"><span>D</span><span>Customer action</span></a></div>
              <nav class="employee-quick-actions"><a href="#" id="employee">Employee action</a></nav>
            </main>
          </div>''')

    def tearDown(self):
        self.browser.close()
        self.playwright.stop()

    def test_modest_density_keeps_captions_input_targets_and_sidebar_contrast(self):
        page = self.page
        computed = lambda selector, prop: page.locator(selector).evaluate("(el, prop) => getComputedStyle(el)[prop]", prop)
        self.assertEqual(computed(".minimia-shell", "fontSize"), "14px")
        self.assertEqual(computed("h1", "fontSize"), "24px")
        self.assertEqual(computed("h2", "fontSize"), "16px")
        self.assertEqual(computed("#caption", "fontSize"), "12px")
        self.assertEqual(computed("input[aria-label]", "fontSize"), "16px")
        self.assertEqual(computed(".ws-nav-search input", "color"), "rgb(255, 255, 255)")
        self.assertGreaterEqual(page.locator("input[aria-label]").bounding_box()["height"], 44)

    def test_all_shortcuts_highlight_surface_and_border_without_moving(self):
        for parent, box in [("#shortcut", "#shortcut .bp-shortcut-icon"), ("#service", "#service"), ("#floating", "#floating .bp-floating-action-icon"), ("#tool", "#tool .contractor-icon"), ("#customer", "#customer > span:first-child"), ("#employee", "#employee")]:
            with self.subTest(shortcut=parent):
                page = self.page
                page.mouse.move(0, 0)
                page.locator(parent).blur()
                style = lambda: page.locator(box).evaluate("el => {const s=getComputedStyle(el); const b=el.getBoundingClientRect(); return {background:s.backgroundColor,border:s.borderColor,width:b.width,height:b.height,transition:s.transitionDuration}}")
                idle = style()
                page.locator(parent).hover()
                hover = style()
                self.assertNotEqual(hover["background"], idle["background"])
                self.assertNotEqual(hover["border"], idle["border"])
                self.assertEqual((hover["width"], hover["height"]), (idle["width"], idle["height"]))
                page.mouse.move(0, 0)
                page.locator(parent).focus()
                page.keyboard.press("Tab")
                page.keyboard.press("Shift+Tab")
                focused = style()
                self.assertEqual(focused["background"], hover["background"])
                self.assertEqual(focused["border"], hover["border"])
                self.assertEqual(focused["transition"], "0s")
                self.assertGreaterEqual(page.locator(parent).bounding_box()["height"], 44)


if __name__ == "__main__":
    unittest.main(verbosity=2)
