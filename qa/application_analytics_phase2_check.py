"""Real browser Phase 2 journeys against disposable fixtures on 18017 / Vite 5179.

Never posts analytics or business actions through a test API client. API requests
below are read-only report/permission verification. Re-start the fixture server
before re-running because draft/application/check-in mutate disposable records.
"""
import argparse
import json
from pathlib import Path
import re
import sqlite3
import time
from urllib.parse import urlencode

from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / 'qa' / 'application-analytics-phase2'
BASE = 'http://127.0.0.1:5179'
FIXTURE = ROOT / 'backend' / '.qa-temp' / 'analytics-phase2-fixtures.json'


def login(page, account, fixture):
    page.goto(BASE + '/login')
    page.locator('input[autocomplete="username"]').fill(account['mobile'])
    page.locator('input[autocomplete="current-password"]').fill(fixture['password'])
    page.get_by_role('button', name=re.compile(r'^Sign in', re.I)).click()
    page.wait_for_url(re.compile(r'/(dashboard|customer-dashboard|applicator)$'))
    page.wait_for_load_state('networkidle')
    page.locator('main').wait_for()


def token(page):
    return {'Authorization': 'Bearer ' + page.evaluate("localStorage.getItem('bharath_access')")}


def read_json(page, path):
    response = page.request.get(BASE + '/api/' + path, headers=token(page))
    assert response.status == 200, (path, response.status, response.text()[:300])
    return response.json()


def screenshot(page, name):
    page.screenshot(path=str(OUTPUT / f'{name}.png'), full_page=True, animations='disabled')


def timeline(admin, user_id, extra=None):
    rows, page_number = [], 1
    while True:
        data = read_json(admin, 'application-analytics/behavior/?' + urlencode({'user': user_id, 'page': page_number, **(extra or {})}))
        rows.extend(data['timeline'])
        if not data['timeline_has_more']:
            return rows, data
        page_number += 1
        assert page_number <= 50, 'Unexpectedly large QA timeline'


def await_actions(admin, user_id, expected, timeout=45, shared_visits=0):
    deadline = time.monotonic() + timeout
    while True:
        rows, data = timeline(admin, user_id)
        actual = {row['action'] for row in rows if row['kind'] == 'feature_action'}
        shared_rows = [row for row in rows if row['kind']=='feature_action' and row['action']=='shared_property_opened']
        if expected <= actual and len(shared_rows) >= shared_visits:
            return rows, data
        assert time.monotonic() < deadline, {'missing': sorted(expected-actual), 'actual': sorted(actual)}
        # Readable browser polling yields to the app's documented 15 second flush.
        admin.wait_for_function('new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(() => resolve(true))))')
        time.sleep(2)


def contractor_journey(page, fixture, inspect=False):
    page.goto(BASE + f"/properties/{fixture['property']}/measurements?measurement={fixture['measurement']}")
    page.wait_for_load_state('networkidle')
    page.get_by_role('link', name='New quotation', exact=True).wait_for()
    screenshot(page, 'contractor-measurements')
    page.get_by_role('link', name='New quotation', exact=True).click()
    page.wait_for_url('**/quotations/new?*')
    page.wait_for_load_state('networkidle')
    page.get_by_label('Area Calculation *', exact=True).select_option(str(fixture['measurement']))
    page.get_by_role('heading', name='Property measurements', exact=True).wait_for()
    if inspect:
        (OUTPUT / 'builder-inspect.txt').write_text(page.locator('main').inner_text(), encoding='utf-8')
        screenshot(page, 'builder-inspect')
        return
    page.get_by_role('button', name='Continue', exact=True).click()
    page.get_by_role('button', name='Add Painting Item', exact=True).click()
    dialog = page.get_by_role('dialog', name='Add Painting Item', exact=True)
    dialog.get_by_role('checkbox', name='Select surface Walls', exact=True).check()
    dialog.get_by_role('checkbox', name='Select Living room', exact=True).check()
    dialog.get_by_label('Service / Product Category', exact=True).select_option(label='Painting')
    dialog.get_by_label('Brand', exact=True).select_option(label='QA Brand')
    dialog.get_by_label('Product', exact=True).select_option(label='QA Interior Emulsion')
    dialog.get_by_label('Description', exact=True).fill('Apply emulsion to prepared walls')
    dialog.get_by_label('Rate', exact=True).fill('20')
    dialog.get_by_role('button', name='Add to Quotation', exact=True).click()
    expect(dialog).not_to_be_visible()
    page.get_by_role('button', name='Continue', exact=True).click()
    screenshot(page, 'contractor-review')
    with page.expect_response(lambda response: response.request.method == 'POST' and response.url.endswith('/quotations/create/')) as saved:
        page.get_by_role('button', name=re.compile(r'^Save Draft$', re.I)).click()
    response = saved.value
    assert response.status == 201, response.text()
    data = response.json()
    assert data['status'] == 'DRAFT' and data['id'] != fixture['initial_quotation']
    page.wait_for_url(f"**/quotations/{data['id']}")
    screenshot(page, 'contractor-draft-saved')
    return {'quotation_id': data['id'], 'status': data['status'], 'response_status': response.status}


def painter_journey(page, fixture):
    page.goto(BASE + '/jobs')
    page.wait_for_load_state('networkidle')
    page.get_by_role('heading', name='Phase2 QA Painting Job', exact=True).wait_for()
    page.get_by_role('button', name=re.compile('View details', re.I)).first.click()
    page.get_by_role('button', name='Apply', exact=True).wait_for()
    screenshot(page, 'painter-job-details')
    page.once('dialog', lambda dialog: dialog.accept('Disposable QA application'))
    with page.expect_response(lambda response: response.request.method == 'POST' and response.url.endswith(f"/jobs/{fixture['job']}/apply/")) as applied:
        page.get_by_role('button', name='Apply', exact=True).click()
    response = applied.value
    assert response.status == 201, response.text()
    data = response.json()
    assert data['status'] == 'APPLIED' and data['application_id']
    screenshot(page, 'painter-job-applied')
    return {'application_id': data['application_id'], 'status': data['status'], 'response_status': response.status}


def customer_journey(page, fixture):
    page.goto(BASE + '/customer-properties')
    page.wait_for_load_state('networkidle')
    link = page.locator(f'a[href="/customer-properties/{fixture["property"]}"]').first
    with page.expect_response(lambda response: response.url.split('?')[0].endswith(f"/quotations/customer-portal/properties/{fixture['property']}/")) as opened:
        link.click()
    response = opened.value
    assert response.status == 200, response.text()
    data = response.json()['property']
    assert data['id'] == fixture['property'] and data['is_primary_contact'] is False
    assert data['can_view_measurements'] is False and data['can_manage_access'] is False
    page.wait_for_load_state('networkidle')
    screenshot(page, 'customer-shared-property')
    # A new authenticated visit via reload exercises initial-mount collection.
    with page.expect_response(lambda response: response.url.split('?')[0].endswith(f"/quotations/customer-portal/properties/{fixture['property']}/")) as reloaded:
        page.reload()
    assert reloaded.value.status == 200
    page.wait_for_load_state('networkidle')
    return {'property_id': data['id'], 'primary_contact': data['is_primary_contact'], 'access': 'VIEW_ONLY'}


def employee_journey(page, fixture):
    page.goto(BASE + '/in-house-applicators')
    page.wait_for_load_state('networkidle')
    page.get_by_label('Assigned site', exact=True).select_option(str(fixture['schedule']))
    with page.expect_response(lambda response: response.request.method == 'POST' and response.url.endswith(f"/jobs/in-house-applicators/{fixture['membership']}/attendance/")) as checked:
        page.get_by_role('button', name='Mark Present', exact=True).click()
    response = checked.value
    assert response.status == 201, response.text()
    data = response.json()
    assert data['status'] == 'PRESENT' and data['approval_status'] == 'PENDING'
    assert data['schedule'] == fixture['schedule']
    page.wait_for_load_state('networkidle')
    screenshot(page, 'employee-attendance-submitted')
    return {'attendance_id': data['id'], 'status': data['status'], 'approval_status': data['approval_status'], 'response_status': response.status}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--inspect', action='store_true', help='Inspect first quotation step without saving')
    args = parser.parse_args()
    OUTPUT.mkdir(exist_ok=True)
    fixture = json.loads(FIXTURE.read_text(encoding='utf-8'))
    assert fixture['initial_events'] == 0
    with sqlite3.connect('file:'+Path(fixture['database']).as_posix()+'?mode=ro', uri=True) as db:
        assert db.execute('SELECT COUNT(*) FROM application_analytics_analyticsevent').fetchone()[0] == 0, 'Restart disposable fixture server before this run'
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        errors, batches, contexts, pages = [], [], [], {}
        results = {'initial_analytics_events': 0, 'journeys': {}, 'reports': {}}
        try:
            for label in ['admin', 'contractor', 'painter', 'customer', 'employee']:
                context = browser.new_context(viewport={'width': 1440, 'height': 1000}, reduced_motion='reduce')
                contexts.append(context)
                page = context.new_page()
                pages[label] = page
                page.on('pageerror', lambda error: errors.append(str(error)))
                page.on('response', lambda response, label=label: batches.append({'account': label, 'status': response.status, 'payload': response.request.post_data_json}) if '/application-analytics/events/' in response.url else None)
                login(page, fixture['accounts'][label], fixture)
            admin = pages['admin']
            results['journeys']['contractor'] = contractor_journey(pages['contractor'], fixture, args.inspect)
            if args.inspect:
                print('Builder inspection captured; no quotation created.')
                return
            results['journeys']['painter'] = painter_journey(pages['painter'], fixture)
            results['journeys']['customer'] = customer_journey(pages['customer'], fixture)
            results['journeys']['employee'] = employee_journey(pages['employee'], fixture)
            expected = {
                'contractor': {'measurement_opened', 'quotation_created', 'draft_saved'},
                'painter': {'job_browsed', 'job_details_opened', 'job_applied'},
                'customer': {'shared_property_opened'},
                'employee': {'attendance_opened', 'check_in_submitted'},
            }
            for label, actions in expected.items():
                page, user = pages[label], fixture['accounts'][label]
                for endpoint in ['report/', 'behavior/']:
                    denied = page.request.get(BASE+'/api/application-analytics/'+endpoint, headers=token(page))
                    assert denied.status == 403, (label, endpoint, denied.status)
                rows, data = await_actions(admin, user['id'], actions, shared_visits=2 if label=='customer' else 0)
                activity_role = 'EMPLOYEE' if label == 'employee' else user['role']
                assert rows and all(row['role'] == activity_role for row in rows)
                assert data['profile']['bharath_id'] == user['bharath_id']
                assert data['profile']['role'] == user['role']
                assert data['sessions'] and all(session['device'] == 'desktop' for session in data['sessions'])
                assert any(row['kind'] == 'login' for row in rows)
                if label == 'customer':
                    shared_rows = [row for row in rows if row['kind']=='feature_action' and row['action']=='shared_property_opened']
                    assert len(shared_rows) == len({row['visit_id'] for row in shared_rows}) == 2
                session_id = data['sessions'][0]['id']
                scoped_rows, _ = timeline(admin, user['id'], {'session': session_id, 'device': 'desktop'})
                assert scoped_rows and all(row['session_id'] == session_id for row in scoped_rows)
                module = next(row['module'] for row in rows if row['kind']=='feature_action' and row['action'] in actions)
                module_rows, module_data = timeline(admin, user['id'], {'module': module})
                assert module_rows and all(row['module'] == module for row in module_rows)
                assert module_data['module_detail']['module'] == module
                results['reports'][label] = {'user_id': user['id'], 'role': user['role'], 'actions': sorted(actions),
                    'event_count': len(rows), 'session_count': len(data['sessions']), 'module_checked': module,
                    'timeline': rows, 'journey': data['journey'], 'profile': data['profile']}
            assert batches and all(batch['status'] == 201 for batch in batches), [(batch['account'], batch['status']) for batch in batches]
            for batch in batches:
                payload = json.dumps(batch['payload']).lower()
                forbidden = [fixture['password'].lower(), 'disposable qa application', 'phase2 shared home',
                             'apply emulsion', '90000003', 'authorization', 'access_token', 'refresh_token']
                assert not any(value in payload for value in forbidden), 'Private values leaked into analytics'
            with sqlite3.connect('file:'+Path(fixture['database']).as_posix()+'?mode=ro', uri=True) as db:
                saved_quote = results['journeys']['contractor']['quotation_id']
                assert db.execute('SELECT status FROM quotations_quotation WHERE id=?', (saved_quote,)).fetchone() == ('DRAFT',)
                assert db.execute('SELECT status FROM jobs_jobapplication WHERE id=?', (results['journeys']['painter']['application_id'],)).fetchone() == ('APPLIED',)
                assert db.execute('SELECT status, approval_status FROM jobs_applicatorattendance WHERE id=?', (results['journeys']['employee']['attendance_id'],)).fetchone() == ('PRESENT','PENDING')
                results['database_event_count'] = db.execute('SELECT COUNT(*) FROM application_analytics_analyticsevent').fetchone()[0]
            assert not errors, errors
            admin.goto(BASE+'/application-analytics')
            admin.get_by_role('navigation', name='Analytics sections').get_by_role('button', name='User Analytics', exact=True).click()
            for label in expected:
                admin.get_by_label('Bharath ID', exact=True).fill(fixture['accounts'][label]['bharath_id'])
                admin.get_by_role('button', name='Search user', exact=True).click()
                admin.get_by_role('button', name=re.compile('^'+fixture['accounts'][label]['bharath_id']+r'\s')).click()
                admin.get_by_role('heading', name='Session timeline', exact=True).wait_for()
                admin.get_by_role('heading', name='Engagement by screen', exact=True).wait_for()
                screenshot(admin, f'admin-{label}-timeline')
            results['admin_ui_users_reviewed'] = list(expected)
            results.update(status='PASS', browser_errors=errors, ingestion_requests=len(batches),
                           ingestion_statuses=[batch['status'] for batch in batches], private_payload_check='PASS')
            (OUTPUT / 'result.json').write_text(json.dumps(results, indent=2), encoding='utf-8')
            print(json.dumps({key:value for key,value in results.items() if key!='reports'}, indent=2))
        except Exception as error:
            for label, page in pages.items():
                try:
                    (OUTPUT / f'failure-{label}.txt').write_text(page.locator('main').inner_text(), encoding='utf-8')
                    page.screenshot(path=str(OUTPUT / f'failure-{label}.png'), timeout=5000)
                except Exception:
                    pass
            (OUTPUT / 'failure.json').write_text(json.dumps({'error':str(error), 'browser_errors':errors,
                'ingestion_statuses':[(batch['account'],batch['status']) for batch in batches]}, indent=2), encoding='utf-8')
            raise
        finally:
            browser.close()


if __name__ == '__main__':
    main()
