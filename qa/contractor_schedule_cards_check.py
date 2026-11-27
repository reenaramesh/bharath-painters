"""Check finance cards using only the disposable fixture server."""
import json
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

root = Path(__file__).resolve().parents[1]
metadata = json.loads((root / 'backend/.qa-temp/schedule-browser-session.json').read_text())
screens = root / 'docs/previews/contractor-schedule-cards-2026-10-26'
screens.mkdir(parents=True, exist_ok=True)
with sync_playwright() as runner:
    browser = runner.chromium.launch()
    context = browser.new_context(viewport={'width':1440, 'height':1000})
    session = metadata['sessions']['contractor']
    headers = {'Authorization':'Bearer ' + session['access']}
    api = 'http://127.0.0.1:18016/api/jobs/work-schedules/'
    schedules = context.request.get(api, headers=headers).json()
    schedule = next(row for row in schedules if row['quotation_number'] == 'STEPS-START-QA')
    assert schedule['status'] == 'IN_PROGRESS'
    assert not schedule['customer_accepted'] and not schedule['contractor_accepted']
    assert schedule['painters'][0]['status'] == 'ASSIGNED'
    if schedule['payment_status'] != 'CONFIRMED':
        response = context.request.post(api + str(schedule['id']) + '/payment/', headers=headers,
            data={'action':'RECORD', 'amount':'500', 'mode':'UPI', 'reference':'QA-RECEIPT-123'})
        assert response.status == 200, response.text()
    context.add_init_script('const session=' + json.dumps(session) + ";localStorage.setItem('bharath_user',JSON.stringify(session.user));localStorage.setItem('bharath_access',session.access);localStorage.setItem('bharath_refresh',session.refresh);")
    page = context.new_page()
    page.goto('http://127.0.0.1:5178/work-schedules')
    record = page.locator('article').filter(has=page.get_by_role('heading', name='STEPS-START-QA', exact=True))
    record.get_by_role('button', name='View details', exact=True).click()
    cards = record.locator('.schedule-detail-cards')
    expect(cards.get_by_role('heading', name='Payment details')).to_be_visible()
    expect(cards.locator('.schedule-payment-amount')).to_have_text('₹500')
    expect(cards.get_by_role('button', name='Download receipt')).to_be_visible()
    expect(cards.get_by_text('QA-RECEIPT-123', exact=True)).to_be_visible()
    for width in (1440,768,390,360):
        page.set_viewport_size({'width':width,'height':1000})
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'), width
        boxes = cards.locator('.schedule-detail-card').evaluate_all('els=>els.map(el=>({width:el.getBoundingClientRect().width,top:el.getBoundingClientRect().top}))')
        assert max(row['width'] for row in boxes) - min(row['width'] for row in boxes) < 2
        if width == 1440:
            assert len({row['top'] for row in boxes}) == 1
        else:
            assert len({row['top'] for row in boxes}) == 3
        cards.screenshot(path=str(screens / f'payment-cards-{width}.png'))
    context.close()
    browser.close()
print('PASS: independent start preserved consent; payment after start, amount, receipt, equal-width desktop cards and stacked mobile cards.')
