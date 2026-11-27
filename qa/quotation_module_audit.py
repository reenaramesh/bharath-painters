import argparse
import json
from pathlib import Path
from playwright.sync_api import sync_playwright

parser = argparse.ArgumentParser()
parser.add_argument('--phase', default='before')
parser.add_argument('--extra', action='store_true')
parser.add_argument('--legacy', action='store_true')
parser.add_argument('--supplement', action='store_true')
args = parser.parse_args()
out = Path(__file__).parent / 'quotation-module' / args.phase
out.mkdir(parents=True, exist_ok=True)
results = []
with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_page()
    page.set_default_timeout(7000)
    errors = []
    page.on('pageerror', lambda error: errors.append(str(error)))
    page.route('**/quotation-ui-audit', lambda route: route.fulfill(content_type='text/html', body='<html><body><div id="check"></div></body></html>'))

    def mount(screen, options):
        errors.clear()
        page.goto('http://127.0.0.1:5173/quotation-ui-audit')
        page.evaluate('''async ({screen,options}) => {
          const Refresh = await import('/@react-refresh');
          Refresh.default.injectIntoGlobalHook(window);
          window.$RefreshReg$=()=>{}; window.$RefreshSig$=()=>type=>type;
          window.__vite_plugin_react_preamble_installed__=true;
          const {mountAudit}=await import('/src/preview/quotationAudit.mjs');
          await mountAudit(screen,options);
        }''', {'screen': screen, 'options': options})
        page.wait_for_timeout(700)

    def capture(label):
        overflow = page.evaluate('document.documentElement.scrollWidth > innerWidth')
        dialogs = page.get_by_role('dialog').count()
        missing = page.evaluate('''() => [...document.querySelectorAll('input:not([type="hidden"]),select,textarea')].filter(el=>!el.labels?.length&&!el.getAttribute('aria-label')&&!el.getAttribute('aria-labelledby')).map(el=>({tag:el.tagName,placeholder:el.placeholder}))''')
        page.screenshot(path=str(out / f'{width}-{label}.png'), full_page=dialogs == 0)
        results.append({'width': width, 'screen': label, 'overflow': overflow, 'dialogs': dialogs, 'unnamed_fields': missing, 'errors': errors.copy()})

    for width in [360, 390, 490, 768, 1024, 1440]:
        page.set_viewport_size({'width': width, 'height': 900})
        if args.supplement:
            try:
                mount('QuotationBuilder', {'measured': True})
                page.locator('.gq-room-name').first.click()
                capture('measurement-room-details')
                page.keyboard.press('Escape')
                page.get_by_role('button', name='Continue', exact=True).click()
                page.locator('button').filter(has_text='Add General Service').click()
                capture('add-general-service')
                page.keyboard.press('Escape')
                page.locator('button').filter(has_text='Add Special Wall').first.click()
                capture('add-grouped-special-wall')
                page.keyboard.press('Escape')
                page.locator('.gq-room-surface-trigger').first.click()
                capture('assigned-room-contributions')
                page.keyboard.press('Escape')
                mount('QuotationBuilder', {})
                page.get_by_role('button', name='Continue', exact=True).click()
                page.get_by_role('button', name='Add Item', exact=True).click()
                page.get_by_role('button', name='Save Item', exact=True).click()
                capture('item-validation')
                mount('QuotationEdit', {'status': 'SENT'})
                capture('read-only-edit')
            except Exception as error:
                results.append({'width': width, 'screen': 'supplement', 'failure': str(error)[:700], 'errors': errors.copy()})
                print(f'{width}: {error}', flush=True)
            continue
        if args.legacy:
            try:
                mount('SpecialWallSheet', {})
                capture('legacy-special-wall')
                page.keyboard.press('Escape')
                assert page.get_by_role('dialog').count() == 0
                mount('QuotationBuilder', {'measured': True, 'legacy': True})
                page.get_by_role('button', name='Continue', exact=True).click()
                capture('legacy-measured-step2')
                page.locator('button').filter(has_text='Edit specifications').first.click()
                capture('legacy-measured-item-popup')
                page.keyboard.press('Escape')
                mount('QuotationBuilder', {'create': True, 'measured': True, 'exterior': True})
                page.get_by_role('textbox', name='Customer', exact=True).fill('Srinivasa')
                page.get_by_role('button').filter(has_text='Srinivasa Rao').first.click()
                page.get_by_role('combobox', name='Property', exact=True).select_option('2')
                page.locator('#quotation-area-calculation').select_option(index=1)
                page.get_by_role('button', name='Continue', exact=True).click()
                capture('exterior-step2')
                if width < 768:
                    page.locator('.quotation-step-card .md\\:hidden button').first.click()
                    capture('exterior-selected-area-popup')
                    page.keyboard.press('Escape')
            except Exception as error:
                results.append({'width': width, 'screen': 'legacy-editors', 'failure': str(error)[:700], 'errors': errors.copy()})
                print(f'{width}: {error}', flush=True)
            continue
        if args.extra:
            try:
                mount('QuotationBuilder', {'create': True})
                capture('create-step1')
                page.locator('button').filter(has_text='New Customer').click()
                capture('add-customer')
                page.keyboard.press('Escape')
                page.get_by_role('textbox', name='Customer', exact=True).fill('Srinivasa')
                page.get_by_role('button').filter(has_text='Srinivasa Rao').first.click()
                page.get_by_role('combobox', name='Property', exact=True).select_option('2')
                page.locator('button').filter(has_text='Add Property').click()
                capture('add-property')
                page.keyboard.press('Escape')
                mount('QuotationBuilder', {})
                page.get_by_role('button', name='Continue', exact=True).click()
                page.get_by_role('button', name='Open work item 1', exact=True).click()
                capture('view-item')
                page.get_by_role('button', name='Edit work item 1', exact=True).click()
                capture('edit-item')
                page.locator('.qp-line-popup input[type="number"]').last.scroll_into_view_if_needed()
                capture('edit-item-rate-footer')
                page.get_by_role('button', name='Add room', exact=True).click()
                capture('add-room-inline')
                page.get_by_role('textbox', name='New room name').fill('New room with a long descriptive name')
                capture('add-room-filled')
                confirmations = []
                def cancel_delete(dialog):
                    confirmations.append(dialog.message)
                    dialog.dismiss()
                page.once('dialog', cancel_delete)
                page.get_by_role('button', name='Delete editor item').click()
                assert confirmations, 'Expected existing deletion confirmation'
                capture('delete-cancelled')
                page.keyboard.press('Escape')
                mount('QuotationBuilder', {'measured': True})
                page.get_by_role('button', name='Continue', exact=True).click()
                page.locator('.gq-assignment-actions').get_by_role('button', name='Edit', exact=True).first.click()
                capture('sqft-edit-area-selection')
                page.get_by_role('dialog').get_by_role('button', name='Continue', exact=True).click()
                capture('sqft-edit-materials-rate')
                page.keyboard.press('Escape')
                mount('CustomerQuotation', {})
                if width < 768:
                    page.locator('.customer-quotation-scope button').filter(has_text='View details').first.click()
                    capture('customer-item-popup')
                    page.keyboard.press('Escape')
                mount('QuotationDetail', {})
                if width < 768:
                    page.locator('.quotation-items .grid button').first.click()
                    capture('contractor-item-popup')
                    page.keyboard.press('Escape')
                capture('detail-link-controls')
                mount('QuotationDetail', {'status': 'SENT'})
                page.get_by_role('button', name='Share', exact=True).click()
                capture('share-popup')
                page.keyboard.press('Escape')
                mount('QuotationDetail', {'status': 'COMPLETED'})
                page.locator('button').filter(has_text='Create final invoice').click()
                capture('invoice-code-popup')
                page.keyboard.press('Escape')
                mount('CustomerQuotation', {'status': 'SENT'})
                page.locator('button').filter(has_text='Request quotation changes').click()
                capture('customer-revision-popup')
                page.keyboard.press('Escape')
            except Exception as error:
                results.append({'width': width, 'screen': 'extra-dialogs', 'failure': str(error)[:700], 'errors': errors.copy()})
                print(f'{width}: {error}', flush=True)
            continue
        for screen in ['Quotations', 'QuotationDetail', 'QuotationEdit', 'CustomerQuotations', 'CustomerQuotation', 'CustomerQuotationHistory']:
            try:
                mount(screen, {})
                capture(screen)
            except Exception as error:
                results.append({'width': width, 'screen': screen, 'failure': str(error)[:400]})
        for measured in [False, True]:
            kind = 'sqft' if measured else 'lumpsum'
            try:
                mount('QuotationBuilder', {'measured': measured})
                capture(kind + '-step1')
                page.get_by_role('button', name='Continue', exact=True).click()
                capture(kind + '-step2')
                if not measured:
                    page.get_by_role('button', name='Add Item', exact=True).click()
                    capture(kind + '-add-item')
                    page.get_by_role('button', name='Close work item').click()
                mount('QuotationBuilder', {'measured': measured, 'review': True})
                capture(kind + '-step3')
                if width < 768:
                    page.get_by_role('button', name='Open work item 1', exact=True).click()
                elif not measured:
                    page.get_by_role('button', name='Edit pricing for work item 1').click()
                if page.get_by_role('dialog').count():
                    capture(kind + '-pricing-popup')
                    page.get_by_role('button', name='Close work item').click()
                page.get_by_role('button', name='Preview quotation', exact=True).click()
                capture(kind + '-preview')
            except Exception as error:
                results.append({'width': width, 'screen': kind, 'failure': str(error)[:400]})
        for state in ['empty', 'error', 'loading']:
            mount('Quotations', {'state': state})
            capture('list-' + state)
    browser.close()
(out / 'results.json').write_text(json.dumps(results, indent=2), encoding='utf-8')
print(json.dumps({'captures': len(results), 'failures': [r for r in results if r.get('failure') or r.get('errors') or r.get('overflow') or r.get('unnamed_fields')]}, indent=2))
