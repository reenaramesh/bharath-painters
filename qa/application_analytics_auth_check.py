"""Real JWT refresh and logout-tail regression check against disposable QA server."""
import json
from pathlib import Path
import re
from playwright.sync_api import sync_playwright

BASE = 'http://127.0.0.1:5178'
with sync_playwright() as playwright:
    browser = playwright.chromium.launch()
    context = browser.new_context(viewport={'width': 1440, 'height': 900})
    page = context.new_page()
    batches, refreshes = [], []
    def response_received(response):
        if '/application-analytics/events/' in response.url:
            batches.append({'status': response.status, 'ids': [event['id'] for event in response.request.post_data_json['events']]})
        if '/accounts/token/refresh/' in response.url:
            refreshes.append(response.status)
    page.on('response', response_received)
    page.goto(BASE + '/login')
    page.locator('input[autocomplete="username"]').fill('9000000201')
    page.locator('input[autocomplete="current-password"]').fill('Analytics-QA-Only-2026')
    page.get_by_role('button', name=re.compile('^Sign in', re.I)).click()
    page.wait_for_url('**/dashboard')
    page.wait_for_load_state('networkidle')
    # An invalid access token exercises the same 401/refresh path as expiration.
    page.evaluate("localStorage.setItem('bharath_access','expired-qa-only-access-token')")
    # Simulate a hidden-tab transition to flush immediately, before unrelated
    # notification polls can refresh the token. These are real queued events.
    page.evaluate("Object.defineProperty(document,'visibilityState',{configurable:true,get:()=> 'hidden'}); document.dispatchEvent(new Event('visibilitychange'))")
    page.wait_for_timeout(2000)
    assert any(row['status'] == 401 for row in batches), {'batches': batches, 'refreshes': refreshes, 'invalid_token_remains': page.evaluate("localStorage.getItem('bharath_access') === 'expired-qa-only-access-token'")}
    failed = next(row for row in batches if row['status'] == 401)
    assert any(row['status'] == 201 and row['ids'] == failed['ids'] for row in batches), batches
    assert 200 in refreshes, refreshes
    page.evaluate("Object.defineProperty(document,'visibilityState',{configurable:true,get:()=> 'visible'}); document.dispatchEvent(new Event('visibilitychange'))")
    page.get_by_role('link', name='Properties', exact=True).first.click()
    page.wait_for_url('**/properties')
    page.wait_for_load_state('networkidle')
    before_logout = len(batches)
    page.get_by_role('button', name='Logout', exact=True).first.click()
    page.wait_for_url('**/login')
    page.wait_for_timeout(1000)
    assert any(row['status'] == 201 for row in batches[before_logout:]), batches
    result = {'jwt_refresh_preserved_event_ids': True, 'logout_tail_ingested': True, 'ingestion_statuses': [row['status'] for row in batches], 'refresh_statuses': refreshes}
    output = Path(__file__).resolve().parent / 'application-analytics' / 'auth-result.json'
    output.write_text(json.dumps(result, indent=2))
    print(json.dumps(result, indent=2))
    browser.close()
