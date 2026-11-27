"""Chat composer and native tools popover against isolated real Django APIs."""
import importlib.util
import json
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'output/chat-composer'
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
from quotations.models import ChatConversation, ChatMessage

spec = importlib.util.spec_from_file_location('browser_helpers', ROOT / 'qa/application_audit_browser_workflows.py')
helpers = importlib.util.module_from_spec(spec)
spec.loader.exec_module(helpers)
helpers.OUT = OUT
expect.set_options(timeout=20000)

class ChatComposerTests(WorkflowFixtures, LiveServerTestCase):
    frontend = 'http://127.0.0.1:5187'
    host = '127.0.0.1'
    make_context = helpers.RealBrowserWorkflowTests.make_context
    login = helpers.RealBrowserWorkflowTests.login

    def setUp(self):
        WorkflowFixtures.setUp(self)
        self.conversation = ChatConversation.objects.create(contractor=self.contractor, painter=self.painter)
        ChatMessage.objects.create(conversation=self.conversation, sender=self.painter, text='Chat composer isolated QA')

    def test_composer_and_tools(self):
        result = {'api': [], 'payment_requests': [], 'blocked_external': [], 'page_errors': [], 'screenshots': [], 'widths': [], 'status': 'running', 'keyboard_note': 'Desktop Chromium visual viewport resize simulation; no physical mobile keyboard'}
        with sync_playwright() as p:
            browser = p.chromium.launch()
            context = self.make_context(browser, result)
            page = context.new_page()
            page.on('pageerror', lambda e: result['page_errors'].append(str(e)))
            try:
                self.login(page, self.contractor)
                page.goto(self.frontend + f'/messages?conversation={self.conversation.pk}')
                page.wait_for_load_state('networkidle')
                textarea = page.get_by_role('textbox', name='Write a message', exact=True)
                expect(textarea).to_be_visible()
                expect(page.get_by_role('button', name='Groups', exact=True)).to_have_count(0)
                expect(page.get_by_role('button', name='Archived', exact=True)).to_have_count(0)
                tools = page.get_by_role('button', name='Message tools', exact=True)
                panel = page.locator('.chat-composer-popover')
                for width in (320, 360, 390, 430, 768, 1440):
                    page.set_viewport_size({'width': width, 'height': 844})
                    textarea.fill('One line')
                    initial = textarea.evaluate('(e)=>e.getBoundingClientRect().height')
                    textarea.fill('One\nTwo\nThree')
                    grown = textarea.evaluate('(e)=>e.getBoundingClientRect().height')
                    self.assertGreater(grown, initial)
                    # fill models multiline paste, then real keystrokes/newline at end.
                    textarea.fill('\n'.join(f'Line {i} long message wraps to the next line on mobile' for i in range(30)))
                    textarea.press('End')
                    textarea.press('Control+End')
                    textarea.press('Shift+Enter')
                    textarea.press_sequentially('LATEST TYPED LINE')
                    page.wait_for_timeout(100)
                    dimensions = textarea.evaluate('(e)=>({height:e.clientHeight,scroll:e.scrollHeight,top:e.scrollTop,caret:e.selectionEnd,length:e.value.length})')
                    self.assertLessEqual(dimensions['height'], 160)
                    self.assertLessEqual(dimensions['scroll']-dimensions['top']-dimensions['height'], 2)
                    self.assertEqual(dimensions['caret'],dimensions['length'])
                    self.assertLessEqual(page.evaluate('document.documentElement.scrollWidth'),width+1)
                    path=OUT / f'composer-{width}.png'
                    page.screenshot(path=str(path), full_page=True)
                    result['screenshots'].append(path.name)
                    result['widths'].append({'width':width,'initial':initial,'grown':grown,**dimensions})
                    # Simulate keyboard-reduced visual viewport, keeping composer on-screen.
                    page.set_viewport_size({'width': width, 'height': 420})
                    textarea.press_sequentially(' keyboard')
                    page.wait_for_timeout(100)
                    reduced=textarea.evaluate('(e)=>({height:e.clientHeight,scroll:e.scrollHeight,top:e.scrollTop,bottom:e.getBoundingClientRect().bottom})')
                    self.assertLessEqual(reduced['height'],126)
                    self.assertLessEqual(reduced['scroll']-reduced['top']-reduced['height'],2)
                    self.assertLessEqual(reduced['bottom'],420)
                    result['widths'][-1]['reduced_viewport']=reduced
                    page.set_viewport_size({'width':width,'height':844})
                    textarea.fill('')
                    expect(textarea).to_have_value('')
                    self.assertEqual(textarea.evaluate('(e)=>e.getBoundingClientRect().height'),44)
                    tools.focus()
                    tools.press('Enter')
                    expect(panel).to_be_visible()
                    attach=panel.get_by_role('button',name='Attach media or file',exact=True)
                    expect(attach).to_be_focused()
                    page.keyboard.press('Tab')
                    expect(panel.get_by_role('button',name='Choose paint colour',exact=True)).to_be_focused()
                    page.keyboard.press('Escape')
                    expect(panel).not_to_be_visible()
                    expect(tools).to_be_focused()
                    tools.click()
                    textarea.click()
                    expect(panel).not_to_be_visible()
                # Existing attachment chooser, preview and removal.
                tools.click()
                with page.expect_file_chooser() as choice:
                    panel.get_by_role('button',name='Attach media or file',exact=True).click()
                choice.value.set_files({'name':'chat-qa.pdf','mimeType':'application/pdf','buffer':b'%PDF-1.4\nchat QA\n%%EOF'})
                expect(page.get_by_role('button',name='Remove chat-qa.pdf',exact=True)).to_be_visible()
                page.get_by_role('button',name='Remove chat-qa.pdf',exact=True).click()
                expect(page.get_by_role('button',name='Remove chat-qa.pdf',exact=True)).to_have_count(0)
                # Existing palette dialog and real colour catalogue response.
                tools.click()
                panel.get_by_role('button',name='Choose paint colour',exact=True).click()
                expect(page.get_by_role('dialog',name='Paint colours',exact=True)).to_be_visible()
                expect(page.get_by_role('button',name='Send colour',exact=True)).to_be_disabled()
                page.get_by_role('button',name='Close colour picker',exact=True).click()
                # Actual message POST through existing first-send acknowledgement.
                textarea.fill('QA sent composer message\nLatest sent line')
                page.get_by_role('button',name='Send message',exact=True).click()
                acknowledge=page.get_by_role('button',name='I understand · Send',exact=True)
                if acknowledge.is_visible(): acknowledge.click()
                expect(textarea).to_have_value('')
                self.assertEqual(textarea.evaluate('(e)=>e.getBoundingClientRect().height'),44)
                expect(page.get_by_text('QA sent composer message',exact=False).first).to_be_visible()
                self.assertEqual(result['page_errors'],[])
                self.assertEqual([r for r in result['api'] if r['status']>=400],[])
                result['status']='passed'
            except BaseException:
                result['status']='failed'
                page.screenshot(path=str(OUT/'failure.png'),full_page=True)
                (OUT/'failure-dom.txt').write_text(page.locator('body').inner_text(),encoding='utf-8')
                raise
            finally:
                (OUT/'browser-result.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
                context.close()
                browser.close()

if __name__ == '__main__':
    raise SystemExit(helpers.run())

