import json
from pathlib import Path
from playwright.sync_api import sync_playwright
from reportlab.pdfgen import canvas

out = Path(__file__).parent / 'quotation-module' / 'pdf'
out.mkdir(parents=True, exist_ok=True)
pdf = out / 'quotation-ui-fixture.pdf'
c = canvas.Canvas(str(pdf))
c.drawString(50, 780, 'Synthetic quotation UI preview')
c.drawString(50, 755, 'For layout verification only; no live customer data.')
c.save()
results = []
with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_page()
    page.set_default_timeout(7000)
    page.route('**/quotation-ui-audit', lambda route: route.fulfill(content_type='text/html', body='<html><body><div id="check"></div></body></html>'))
    page.route('**/ui-fixture.pdf', lambda route: route.fulfill(content_type='application/pdf', body=pdf.read_bytes()))
    for width in [360, 390, 490, 768, 1024, 1440]:
        page.set_viewport_size({'width': width, 'height': 900})
        page.goto('http://127.0.0.1:5173/quotation-ui-audit')
        page.evaluate('''async () => {
          const Refresh = await import('/@react-refresh');
          Refresh.default.injectIntoGlobalHook(window);
          window.$RefreshReg$=()=>{};window.$RefreshSig$=()=>type=>type;
          window.__vite_plugin_react_preamble_installed__=true;
          const {mountAudit}=await import('/src/preview/quotationAudit.mjs');
          await mountAudit('Quotations');
        }''')
        page.get_by_role('heading', name='Quotations', exact=True).wait_for()
        page.evaluate('''async () => {
          const {previewPdf}=await import('/src/components/PdfPreview.jsx');
          const blob=await (await fetch('/ui-fixture.pdf')).blob();
          previewPdf(blob,'QT-UI-AUDIT.pdf');
        }''')
        page.get_by_role('dialog', name='Quotation PDF preview').wait_for()
        if width < 768:
            page.locator('canvas').first.wait_for(state='visible', timeout=30000)
            page.wait_for_timeout(700)
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        page.screenshot(path=str(out / f'{width}-pdf-preview.png'), full_page=False)
        page.keyboard.press('Escape')
        assert page.get_by_role('dialog').count() == 0
        results.append({'width': width, 'pdf_preview': 'opened, rendered, closed; no page overflow'})
    browser.close()
(out / 'results.json').write_text(json.dumps(results, indent=2), encoding='utf-8')
print(json.dumps(results, indent=2))
