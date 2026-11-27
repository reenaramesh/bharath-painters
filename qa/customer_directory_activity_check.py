"""Real Customers component with synthetic intercepted HTTP data; no backend writes."""
import json
from playwright.sync_api import sync_playwright, expect
from premium_ui_check import OUT, load_bundle, new_actor, visit, inspect, shot


def main():
    errors, checks = [], []
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        bundle = load_bundle(browser)
        customers = bundle['responses']['/quotations/customers/']
        rows = customers if isinstance(customers, list) else customers['results']
        base = {**rows[0], 'connection_status': 'CONNECTED', 'account_status': 'ACTIVE', 'is_saved_contact': False}
        bundle['responses']['/quotations/customers/'] = [
            {**base, 'last_activity_at': '2026-10-29T04:30:00Z'},
            {**base, 'id': 712, 'name': 'QA no recorded activity', 'last_activity_at': None},
        ]
        context, page, api = new_actor(browser, bundle, 'CONTRACTOR', errors)
        try:
            visit(page, '/customers')
            expect(page.get_by_role('heading', name='Customers', exact=True)).to_be_visible()
            for width in [360, 390, 430, 1440]:
                page.set_viewport_size({'width': width, 'height': 1000})
                surface = page.locator('.customer-directory-desktop' if width == 1440 else '.customer-directory-cards')
                expect(surface).to_be_visible()
                expect(surface.locator('time')).to_have_count(1)
                expect(surface.locator('time')).to_have_attribute('datetime', '2026-10-29T04:30:00Z')
                expect(surface.get_by_text('No recorded activity', exact=True)).to_be_visible()
                check = inspect(page, 'CONTRACTOR', '/customers', width)
                assert check['passed'], check
                checks.append(check)
                if width in [390, 1440]:
                    shot(page, f'customer-relationships-last-activity-{width}', full=True)
            page.get_by_role('button', name='Last activity', exact=True).click()
            expect(page.locator('th[aria-sort="ascending"]')).to_contain_text('Last activity')
            assert not errors, errors
            result = {'passed': True, 'checks': checks, 'page_errors': errors,
                      'fixture_limitations': sorted(set(api.unknown)), 'backend_requests': 0,
                      'scope': 'Synthetic HTTP fixtures; backend permissions tested separately'}
            (OUT / 'customer-relationships-last-activity.json').write_text(json.dumps(result, indent=2), encoding='utf-8')
            print('PASS: last activity table/cards, empty state and sorting; four widths; zero geometry/page errors.')
        finally:
            context.unroute_all(behavior='ignoreErrors')
            context.close()
            browser.close()


if __name__ == '__main__':
    main()
