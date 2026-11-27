"""Actual auth UI/API workflow using a disposable Django server and local file email only."""
import argparse
import re
import time
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright, expect
expect.set_options(timeout=30000)

parser = argparse.ArgumentParser()
parser.add_argument('--email-dir', type=Path, required=True)
parser.add_argument('--backend', default='http://127.0.0.1:18001')
parser.add_argument('--frontend', default='http://127.0.0.1:5173')
parser.add_argument('--mobile', default='9876500091')
parser.add_argument('--role', choices=['CUSTOMER','CONTRACTOR','PAINTER'], default='CUSTOMER')
args = parser.parse_args()
old_password, new_password = 'BrowseroriginalPass123!', 'BrowserchangedPass456!'
email = f'auth-browser-{args.mobile}@example.invalid'
last_email_signature = None

def latest_code(require_new=False):
    global last_email_signature
    deadline = time.monotonic() + 15
    while time.monotonic() < deadline:
        files = sorted(args.email_dir.glob('*'), key=lambda file: file.stat().st_mtime_ns)
        if files:
            content = files[-1].read_text()
            matches = re.findall(r'code is (\d{6,10})', content)
            signature = (files[-1].name, hash(content))
            if email in content and matches and (not require_new or signature != last_email_signature):
                last_email_signature = signature
                return matches[-1]
        time.sleep(0.1)
    raise AssertionError('Expected delivered local email with a verification code')

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    context = browser.new_context(viewport={'width': 390, 'height': 844})
    page = context.new_page()
    page_errors, server_errors, auth_responses = [], [], {}
    page.on('pageerror', lambda error: page_errors.append(str(error)))
    def forward(route):
        path = urlsplit(route.request.url).path
        if not path.startswith('/api/'):
            return route.continue_()
        result = route.fetch(url=args.backend + path + ('?' + urlsplit(route.request.url).query if urlsplit(route.request.url).query else ''))
        if result.status >= 500:
            server_errors.append((path, result.status))
        if path.startswith('/api/accounts/') and route.request.method == 'POST':
            auth_responses[path] = (result.status, result.json())
        return route.fulfill(response=result)
    page.route('**/api/**', forward)
    page.goto(args.frontend + ('/customer-register' if args.role == 'CUSTOMER' else '/register'))
    page.wait_for_load_state('networkidle')
    if args.role == 'PAINTER':
        page.get_by_role('button', name='Employee', exact=True).click()
    page.locator('input[name="name"]').fill('Disposable Auth Browser QA')
    page.locator('input[name="mobile"]').fill(args.mobile)
    page.locator('input[name="email"]').fill(email)
    page.locator('input[name="password"]').fill(old_password)
    page.get_by_role('button', name='Create customer account' if args.role == 'CUSTOMER' else 'Register', exact=True).click()
    code = page.get_by_label('Email verification code')
    expect(code).to_be_visible()
    registration_response = auth_responses[f'/api/accounts/register/{args.role.lower()}/'][1]
    assert 'test_otp' not in registration_response
    mobile_login = context.request.post(args.backend + '/api/accounts/login/', data={'identifier':args.mobile,'password':old_password})
    assert mobile_login.status == 200, ('Pre-verification mobile login', args.role, mobile_login.status)
    unverified_email_login = context.request.post(args.backend + '/api/accounts/login/', data={'identifier':email,'password':old_password})
    assert 400 <= unverified_email_login.status < 500, ('Pre-verification email login', args.role, unverified_email_login.status)
    page.reload()
    page.goto(args.frontend + '/login')
    page.get_by_role('link', name='Verify your email', exact=True).click()
    page.get_by_label('Registered mobile number', exact=True).fill(args.mobile)
    page.get_by_label('Password', exact=True).fill(old_password)
    page.get_by_role('button', name='Send verification code', exact=True).click()
    code = page.get_by_label('Email verification code')
    expect(code).to_be_visible()
    code.fill(latest_code())
    page.get_by_role('button', name='Verify email', exact=True).click()
    expect(page).to_have_url(args.frontend + '/login')
    print('PASS actual', args.role, 'registration, mobile login before email verification, email login refused before verification, reload/resume and delivered-email verification', flush=True)

    page.goto(args.frontend + '/forgot-password')
    page.get_by_label('Account type').select_option(args.role)
    page.get_by_label('Registered mobile number').fill(args.mobile)
    page.get_by_role('button', name='Continue', exact=True).click()
    expect(page.get_by_text(email, exact=True)).to_have_count(0)
    page.get_by_role('button', name='Send OTP', exact=True).click()
    code = page.get_by_label('Email OTP')
    expect(code).to_be_visible()
    first_challenge = auth_responses['/api/accounts/forgot-password/request/'][1]['challenge_id']
    first_code = latest_code(require_new=True)
    code.fill(first_code)
    assert isinstance(first_challenge, str)
    expect(page.get_by_role('button', name='Resend OTP', exact=True)).to_be_enabled()
    with page.expect_response(lambda response: urlsplit(response.url).path.endswith('/forgot-password/request/')):
        page.get_by_role('button', name='Resend OTP', exact=True).click()
    resend_status, resend_data = auth_responses['/api/accounts/forgot-password/request/']
    assert resend_status < 400, ('Recovery resend', resend_status, resend_data.get('detail', ''))
    expect(code).to_have_value('')
    second_challenge = auth_responses['/api/accounts/forgot-password/request/'][1]['challenge_id']
    assert second_challenge != first_challenge
    second_code = latest_code(require_new=True)
    wrong = ('1' if second_code[0] != '1' else '2') + second_code[1:]
    code.fill(wrong)
    page.get_by_role('button', name='Verify OTP', exact=True).click()
    expect(page.get_by_role('alert')).to_contain_text('invalid or expired')
    code.fill(second_code)
    page.get_by_role('button', name='Verify OTP', exact=True).click()
    password = page.get_by_label('Create New Password', exact=True)
    expect(password).to_be_visible()
    reset_token = auth_responses['/api/accounts/forgot-password/verify/'][1]['reset_token']
    password.fill(new_password)
    page.get_by_label('Confirm New Password', exact=True).fill(new_password)
    page.get_by_role('button', name='Update password', exact=True).click()
    expect(page).to_have_url(args.frontend + '/login')
    expect(page.get_by_text('Password reset successful.', exact=False)).to_be_visible()
    replay = context.request.post(args.backend + '/api/accounts/forgot-password/confirm/', data={'reset_token':reset_token,'new_password':'ReplaydifferentPass789!','confirm_password':'ReplaydifferentPass789!'})
    assert replay.status == 400, ('Reset token replay', replay.status)
    print('PASS actual recovery, resend replacement, wrong code, password reset and one-use reset token', flush=True)

    page.get_by_role('textbox', name='Mobile number or verified email', exact=True).fill(email)
    page.locator('input[autocomplete="current-password"]').fill(old_password)
    page.get_by_role('button', name='Sign in', exact=True).click()
    expect(page.get_by_role('alert')).to_be_visible()
    page.locator('input[autocomplete="current-password"]').fill(new_password)
    page.get_by_role('button', name='Sign in', exact=True).click()
    expect(page).to_have_url(args.frontend + ('/customer-dashboard' if args.role == 'CUSTOMER' else '/dashboard'))
    page.wait_for_load_state('networkidle')
    page.unroute_all(behavior='wait')
    assert not page_errors, page_errors
    assert not server_errors, server_errors
    browser.close()
print('PASS actual verified-email login: old password rejected; new password opens the role dashboard. No real email transport or business database used.')
