"""Automated employee auth journey; disposable loopback API and file email only."""
import argparse
import re
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright, expect
expect.set_options(timeout=30000)

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--email-dir', type=Path, required=True)
parser.add_argument('--backend', default='http://127.0.0.1:18001')
parser.add_argument('--frontend', default='http://127.0.0.1:5173')
args = parser.parse_args()
password = 'EmployeeInitialPassword2026!'
new_password = 'EmployeeChangedPassword2026!'
mobile = '9876520092'
email = 'employee-auth-audit@example.invalid'

def code():
    messages = sorted(args.email_dir.glob('*.log'), key=lambda item: item.stat().st_mtime_ns)
    message = next(item.read_text() for item in reversed(messages) if email in item.read_text())
    return re.search(r'code is (\d{6,10})', message).group(1)

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    context = browser.new_context(viewport={'width':390, 'height':844})
    api = context.request
    base = args.backend + '/api'
    policy = api.get(base + '/accounts/legal/registration/?role=CONTRACTOR').json()['policy_version']
    registered = api.post(base + '/accounts/register/contractor/', data={
        'mobile':'9876520091','email':'employee-owner-audit@example.invalid','name':'Employee QA owner',
        'password':password,'policy_version':policy,'acceptance_method':'REGISTRATION_SUBMIT',
        'terms_accepted':True,'privacy_notice_acknowledged':True})
    assert registered.status == 201, ('Contractor fixture', registered.status)
    owner = api.post(base + '/accounts/login/', data={'mobile':'9876520091','password':password})
    assert owner.status == 200
    created = api.post(base + '/jobs/my-team/create-applicator/', headers={'Authorization':'Bearer ' + owner.json()['access']},
        data={'name':'Audit Employee','mobile':mobile,'email':email,'employment_type':'IN_HOUSE'})
    assert created.status == 201, ('Employee fixture', created.status)
    activation = urlsplit(created.json()['activation_url']).path
    assert api.post(base + '/accounts/login/', data={'mobile':mobile,'password':password}).status == 401
    page = context.new_page()
    errors = []
    page.on('pageerror', lambda error: errors.append(str(error)))
    def forward(route):
        parsed = urlsplit(route.request.url)
        if not parsed.path.startswith('/api/'):
            return route.continue_()
        response = route.fetch(url=args.backend + parsed.path + ('?' + parsed.query if parsed.query else ''))
        assert response.status < 500, ('API server error', parsed.path, response.status)
        route.fulfill(response=response)
    page.route('**/api/**', forward)
    page.goto(args.frontend + activation)
    page.get_by_label('New password', exact=True).fill(password)
    page.get_by_label('Confirm password', exact=True).fill('DifferentPassword2026!')
    page.get_by_role('button', name='Set password', exact=True).click()
    expect(page.get_by_role('alert')).to_contain_text('Passwords do not match')
    page.get_by_label('Confirm password', exact=True).fill(password)
    page.get_by_role('button', name='Set password', exact=True).click()
    expect(page.get_by_role('main').get_by_role('status')).to_contain_text('Password set successfully')
    token = activation.rsplit('/', 1)[-1]
    assert api.get(base + '/jobs/my-team/employee-activation/' + token + '/').status == 410
    assert api.post(base + '/accounts/login/', data={'mobile':mobile,'password':password}).status == 200
    assert api.post(base + '/accounts/login/', data={'email':email,'password':password}).status == 401
    page.goto(args.frontend + '/verify-email')
    page.get_by_label('Registered mobile number', exact=True).fill(mobile)
    page.get_by_label('Password', exact=True).fill(password)
    page.get_by_role('button', name='Send verification code', exact=True).click()
    verification_code = page.get_by_label('Email verification code')
    expect(verification_code).to_be_visible()
    verification_code.fill(code())
    page.get_by_role('button', name='Verify email', exact=True).click()
    expect(page).to_have_url(args.frontend + '/login')
    page.goto(args.frontend + '/forgot-password')
    page.get_by_label('Account type').select_option('PAINTER')
    page.get_by_label('Registered mobile number', exact=True).fill(mobile)
    page.get_by_role('button', name='Continue', exact=True).click()
    page.get_by_role('button', name='Send OTP', exact=True).click()
    recovery_code = page.get_by_label('Email OTP')
    expect(recovery_code).to_be_visible()
    recovery_code.fill(code())
    page.get_by_role('button', name='Verify OTP', exact=True).click()
    page.get_by_label('Create New Password', exact=True).fill(new_password)
    page.get_by_label('Confirm New Password', exact=True).fill(new_password)
    page.get_by_role('button', name='Update password', exact=True).click()
    expect(page).to_have_url(args.frontend + '/login')
    assert api.post(base + '/accounts/login/', data={'mobile':mobile,'password':password}).status == 401
    login = api.post(base + '/accounts/login/', data={'email':email,'password':new_password})
    assert login.status == 200 and login.json()['user']['role'] == 'PAINTER'
    page.wait_for_load_state('networkidle')
    page.unroute_all(behavior='wait')
    assert not errors, errors
    browser.close()
print('PASS actual employee activation, mismatch, reused link, verification, recovery, reset and unchanged PAINTER role; no real email/business DB')
