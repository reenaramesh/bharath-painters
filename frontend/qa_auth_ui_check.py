"""Auth UI checks with isolated API responses; never sends email or creates real users."""
import argparse
import json
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright, expect

parser = argparse.ArgumentParser()
parser.add_argument('--axe-script', type=Path)
args = parser.parse_args()

OUT = Path(__file__).resolve().parents[1] / 'docs' / 'previews' / 'auth-ui-2026-10-25'
OUT.mkdir(parents=True, exist_ok=True)
POLICY = {'policy_version': 'UI-QA', 'terms_title': 'Terms', 'privacy_title': 'Privacy', 'terms_sections': [], 'privacy_sections': [], 'references': []}
with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    context = browser.new_context(viewport={'width': 390, 'height': 844})
    page = context.new_page()
    errors, writes = [], []
    counters = {'request': 0, 'verify': 0}
    activation = {'lookup_fails': True, 'password_fails': True}
    page.on('pageerror', lambda error: errors.append(str(error)))

    def api(route):
        path = urlsplit(route.request.url).path
        if not path.startswith('/api/'):
            return route.continue_()
        data = {}
        status = 200
        if '/employee-activation/' in path:
            if path.endswith('/invalid/'):
                return route.fulfill(status=404, json={'detail':'Activation link is invalid or expired.'})
            if route.request.method == 'GET':
                if activation['lookup_fails']:
                    return route.fulfill(status=503, json={'detail':'Activation service is temporarily unavailable. Try again.'})
                data = {'name':'QA Employee','mobile':'9876543210'}
            elif activation['password_fails']:
                activation['password_fails'] = False
                data, status = {'password':['Choose a stronger password.']}, 400
            else:
                data = {'detail':'Password set successfully. You can now sign in.'}
        elif path.endswith('/legal/registration/'):
            data = POLICY
        elif path.endswith('/register/contractor/') or path.endswith('/register/painter/') or path.endswith('/register/customer/'):
            data = {'email_verification_pending': True, 'challenge_id': 11, 'masked_email': 'q***@example.invalid', 'resend_after_seconds': 1, 'test_otp': 'UNSAFE-DEVELOPER-CODE', 'property_id': 42}
        elif path.endswith('/register/email/request/'):
            data = {'email_verification_pending': True, 'challenge_id': 12, 'masked_email': 'q***@example.invalid', 'resend_after_seconds': 1}
        elif path.endswith('/register/email/verify/'):
            data = {'email_verified': True}
        elif path.endswith('/forgot-password/lookup/'):
            data = {'can_reset': False, 'masked_email': 'private@example.invalid', 'bharath_id': 'PRIVATE-ACCOUNT'}
        elif path.endswith('/forgot-password/request/'):
            counters['request'] += 1
            data = {'challenge_id': f"opaque-{counters['request']}", 'resend_after_seconds': 1, 'test_otp': 'UNSAFE-DEVELOPER-CODE'}
        elif path.endswith('/forgot-password/verify/'):
            counters['verify'] += 1
            if counters['verify'] == 1:
                return route.fulfill(status=400, json={'otp': ['The code has expired. Request a new code.']})
            data = {'reset_token': 'ui-only-one-use-token'}
        elif path.endswith('/forgot-password/confirm/'):
            data = {'message': 'Password reset.'}
        if route.request.method == 'POST':
            payload = route.request.post_data_json if 'json' in route.request.headers.get('content-type', '') else {}
            writes.append((path, payload))
        return route.fulfill(status=status, json=data)

    page.route('**/api/**', api)
    audit = {}
    def capture(name):
        if args.axe_script:
            if not page.evaluate('Boolean(window.axe)'):
                page.add_script_tag(path=str(args.axe_script))
            violations = page.evaluate('async () => (await axe.run(document.querySelector("main"))).violations.map(v => ({id:v.id, impact:v.impact, nodes:v.nodes.map(n => n.target)}))')
            assert not violations, (name, violations)
        audit[name] = page.locator('h1').evaluate('(el) => ({font:getComputedStyle(el).fontFamily, size:getComputedStyle(el).fontSize, color:getComputedStyle(el).color})')
        for width in (360, 390, 768, 1440):
            page.set_viewport_size({'width': width, 'height': 900})
            assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'), (name, width)
            page.screenshot(path=str(OUT / f'{name}-{width}.png'), animations='disabled', full_page=True)
        page.set_viewport_size({'width': 390, 'height': 844})

    for url in ('/register', '/customer-register'):
        page.goto('http://127.0.0.1:5173' + url)
        page.wait_for_load_state('networkidle')
        page.locator('input[name="name"]').fill('UI QA Account')
        page.locator('input[name="mobile"]').fill('9876543210')
        page.locator('input[name="email"]').fill('qa@example.invalid')
        page.locator('input[name="password"]').fill('Examplepass123!')
        page.get_by_role('button', name='Register' if url == '/register' else 'Create customer account', exact=True).click()
        code = page.get_by_label('Email verification code')
        expect(code).to_be_visible()
        expect(code).to_be_focused()
        expect(page.get_by_text('UNSAFE-DEVELOPER-CODE')).to_have_count(0)
        capture(url[1:] + '-verification')
        code.fill('111111')
        expect(page.get_by_role('button', name='Resend code', exact=True)).to_be_enabled()
        page.get_by_role('button', name='Resend code', exact=True).click()
        expect(code).to_have_value('')
        code.fill('222222')
        page.get_by_role('button', name='Verify email', exact=True).click()
        expect(page).to_have_url('http://127.0.0.1:5173/login')
        assert next(payload for path, payload in reversed(writes) if path.endswith('/register/email/verify/'))['challenge_id'] == 12

    page.goto('http://127.0.0.1:5173/login')
    page.get_by_role('link', name='Verify your email', exact=True).click()
    page.get_by_label('Registered mobile number', exact=True).fill('9876543210')
    page.get_by_label('Password', exact=True).fill('Examplepass123!')
    capture('resume-verification')
    page.get_by_role('button', name='Send verification code', exact=True).click()
    code = page.get_by_label('Email verification code')
    expect(code).to_be_visible()
    capture('resume-verification-code')
    code.fill('123456')
    page.get_by_role('button', name='Verify email', exact=True).click()
    expect(page).to_have_url('http://127.0.0.1:5173/login')
    expect(page.get_by_text('Email verified. Sign in to continue.', exact=True)).to_be_visible()

    page.goto('http://127.0.0.1:5173/forgot-password')
    page.wait_for_load_state('networkidle')
    page.get_by_label('Registered mobile number').fill('9876543210')
    page.get_by_role('button', name='Continue', exact=True).click()
    expect(page.get_by_text('private@example.invalid')).to_have_count(0)
    page.get_by_role('button', name='Send OTP', exact=True).click()
    code = page.get_by_label('Email OTP')
    expect(code).to_be_focused()
    expect(page.get_by_text('UNSAFE-DEVELOPER-CODE')).to_have_count(0)
    capture('recovery-code')
    code.fill('123456')
    page.get_by_role('button', name='Verify OTP', exact=True).click()
    expect(page.get_by_role('alert')).to_contain_text('expired')
    expect(page.get_by_role('button', name='Resend OTP', exact=True)).to_be_enabled()
    page.get_by_role('button', name='Resend OTP', exact=True).click()
    expect(code).to_have_value('')
    code.fill('654321')
    page.get_by_role('button', name='Verify OTP', exact=True).click()
    password = page.get_by_label('Create New Password', exact=True)
    expect(password).to_be_focused()
    password.fill('Betterpass123!')
    page.get_by_label('Confirm New Password', exact=True).fill('Different123!')
    page.get_by_role('button', name='Update password', exact=True).click()
    expect(page.get_by_role('alert')).to_contain_text('Passwords do not match')
    assert not any(path.endswith('/confirm/') for path, payload in writes)
    capture('recovery-password')
    page.get_by_label('Confirm New Password', exact=True).fill('Betterpass123!')
    page.keyboard.press('Tab')
    focus = page.evaluate('({outline:getComputedStyle(document.activeElement).outlineStyle, width:getComputedStyle(document.activeElement).outlineWidth})')
    assert focus['outline'] != 'none' and focus['width'] != '0px', focus
    page.get_by_role('button', name='Update password', exact=True).click()
    expect(page).to_have_url('http://127.0.0.1:5173/login')
    page.goto('http://127.0.0.1:5173/employee-activation/local-ui-token')
    expect(page.get_by_role('alert')).to_contain_text('temporarily unavailable')
    capture('employee-activation-retry')
    activation['lookup_fails'] = False
    page.get_by_role('button', name='Retry loading activation', exact=True).click()
    password = page.get_by_label('New password', exact=True)
    expect(password).to_be_focused()
    password.fill('EmployeePass123!')
    page.get_by_label('Confirm password', exact=True).fill('DifferentPass123!')
    count_before = len(writes)
    page.get_by_role('button', name='Set password', exact=True).click()
    expect(page.get_by_role('alert')).to_contain_text('Passwords do not match')
    assert len(writes) == count_before
    page.get_by_label('Confirm password', exact=True).fill('EmployeePass123!')
    page.get_by_role('button', name='Set password', exact=True).click()
    expect(page.get_by_role('alert')).to_contain_text('stronger password')
    expect(password).to_have_value('EmployeePass123!')
    capture('employee-activation-password')
    page.get_by_role('button', name='Set password', exact=True).click()
    expect(page.locator('main').get_by_role('status')).to_contain_text('Password set successfully')
    expect(page.locator('input')).to_have_count(0)
    capture('employee-activation-success')
    page.goto('http://127.0.0.1:5173/employee-activation/invalid')
    expect(page.get_by_role('alert')).to_contain_text('invalid or expired')
    expect(page.locator('form')).to_have_count(0)
    capture('employee-activation-invalid')

    assert not errors, errors
    (OUT / 'ui-audit.json').write_text(json.dumps({'widths':[360,390,768,1440], 'page_errors': errors, 'axe_enabled':bool(args.axe_script), 'styles':audit}, indent=2))
    browser.close()
print('PASS isolated auth UI: registration/customer verification, resend challenge replacement, generic recovery, expiry error, password mismatch/reset, employee activation retry/validation/success/invalid states, focus and four responsive widths. Screenshots:', OUT)
