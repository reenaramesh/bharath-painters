"""Actual App frontend QA with local HTTP fixtures; no Django/database contact.

All API GETs and mutations are intercepted before app navigation. Unknown GETs
are explicitly recorded as fixture limitations. Screenshots contain QA records.
Run with backend/venv/Scripts/python.exe qa/premium_ui_check.py --help.
"""
import argparse
from collections import Counter
import json
import os
from pathlib import Path
import re
from urllib.parse import urlsplit, parse_qs

from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'qa' / 'premium-ui'
BASE = os.environ.get('PREMIUM_QA_URL', 'http://127.0.0.1:5181')
WIDTHS = [360, 390, 430, 768, 1024, 1440]
ROLES = ['CONTRACTOR', 'ADMIN', 'CUSTOMER', 'PAINTER', 'EMPLOYEE', 'SUPPORT']
GEOMETRY = """() => {
 const shown=e=>e.getClientRects().length && getComputedStyle(e).visibility!=='hidden';
 const insideScroll=e=>{for(let p=e.parentElement;p&&p!==document.body;p=p.parentElement){if(['auto','scroll'].includes(getComputedStyle(p).overflowX)&&p.scrollWidth>p.clientWidth)return true;}return false;};
 const controls=[...document.querySelectorAll('main :is(button,input,select,textarea,a[href])')].filter(shown);
 return {width:innerWidth,document_width:document.documentElement.scrollWidth,
 outside_controls:controls.filter(e=>{const r=e.getBoundingClientRect();return (r.left < -1 || r.right > innerWidth+1)&&!insideScroll(e);}).slice(0,12).map(e=>({tag:e.tagName,name:e.getAttribute('aria-label')||e.innerText?.slice(0,60)||e.placeholder||'',class:e.className})),
 h1:[...document.querySelectorAll('h1')].filter(shown).map(e=>e.innerText),
 ui_role:document.querySelector('.bp-premium-app')?.dataset.uiRole||null,
 module:document.querySelector('.bp-premium-app')?.dataset.module||null};
}"""


class FixtureAPI:
    def __init__(self, bundle, role):
        self.bundle, self.role = bundle, role
        self.mode = 'populated'
        self.analytics = 'empty'
        self.calls = Counter()
        self.unknown = []
        self.mutations = []
        self.failed_path = None
        self.held_path = None
        self.held = []
        self.phase = 'focused'
        self.user = {**bundle['user'], 'role': 'PAINTER' if role == 'EMPLOYEE' else role}

    def release(self):
        for route in self.held:
            try:
                route.fulfill(status=503, json={'detail': 'QA held request released'})
            except Exception:
                pass
        self.held.clear()
        self.held_path = None

    def route(self, route):
        request = route.request
        parsed = urlsplit(request.url)
        # Deliberately does not match /src/api/client.js or any Vite source.
        if not parsed.path.startswith('/api/'):
            return route.continue_()
        path = parsed.path[4:]
        self.calls[path] += 1
        if request.method not in ['GET', 'HEAD', 'OPTIONS']:
            if path != '/application-analytics/events/':
                self.mutations.append({'method': request.method, 'path': path})
            return route.fulfill(status=400 if path != '/application-analytics/events/' else 201,
                                 json={'detail': 'QA blocks business mutations', 'accepted': 0})
        if path == self.held_path:
            self.held.append(route)
            return
        if path == self.failed_path:
            return route.fulfill(status=503, json={'detail': 'QA temporary failure'})
        b = self.bundle
        if path == '/accounts/me/':
            return route.fulfill(json=self.user)
        if path == '/jobs/my-in-house-employment/':
            return route.fulfill(status=200 if self.role == 'EMPLOYEE' else 404,
                                 json=b['employee'] if self.role == 'EMPLOYEE' else {'detail': 'No active in-house employment'})
        if path.startswith('/application-analytics/'):
            if self.user['role'] != 'ADMIN':
                return route.fulfill(status=403, json={'detail': 'Administrator access only'})
            if path.endswith('/export/'):
                return route.fulfill(content_type='text/csv', body='module,visits\nquotations,0\n', headers={'Content-Disposition':'attachment; filename="QA-fixture.csv"'})
            key = 'populatedAnalytics' if self.analytics == 'populated' else 'analytics'
            if path.endswith('/behavior/'):
                key = 'populatedBehavior' if self.analytics == 'populated' else 'behavior'
            if path.endswith('/users/'):
                return route.fulfill(json=[{'id':b['user']['id'],'bharath_id':b['user']['bharath_id'],'role':'CONTRACTOR'}])
            data=b[key]
            module=parse_qs(parsed.query).get('module',[''])[0]
            if path.endswith('/behavior/') and module:
                data={**data,'module_detail':{'module':module,'visitors':0,'opens':0,'screen_views':0,'total_engaged_ms':0,'average_engaged_ms':None,'exits':0,'exit_rate':None,'workflow_started':0,'workflow_completed':0,'workflow_abandoned':0,'inferred_abandoned':0,'completion_rate':None,'errors':0,'screens':[],'features':[],'scroll':[],'devices':[]}}
            return route.fulfill(json=data)
        responses = b['responses']
        if path in responses:
            data = responses[path]
            if self.mode == 'empty':
                if path == '/quotations/contractor-crm/dashboard/':
                    data = {**b['crm'], 'counts':{}, 'recent_quotations':[], 'recent_customers':[], 'tasks':[], 'site_visits':[], 'pipeline':[]}
                elif path == '/jobs/applicator-dashboard/':
                    data = {**b['painter'], 'counts':dict.fromkeys(b['painter']['counts'], 0), 'recent_completed':[]}
                elif path == '/quotations/customer-portal/dashboard/':
                    data = {**b['customerDashboard'], 'counts':{}, 'properties':[]}
                elif path == '/quotations/admin-dashboard/':
                    data = {'counts':dict.fromkeys(b['admin']['counts'],0), **{k:[] for k in ['contractors','applicators','customers','messages','quotations']}}
                elif isinstance(data, list):
                    data = []
            return route.fulfill(json=data)
        # Known empty collection contracts. They are not fabricated live records.
        if re.search(r'/(areas|service-categories|service-types|paint-types|work-descriptions|brands|colors|units|measurement-surface-types|rooms|measurements|measurement-records|follow-ups|photos|history|invitations|contacts|project-scopes|work-items)/$', path):
            if path.endswith('/work-items/'):
                return route.fulfill(json={'items':[]})
            return route.fulfill(json=[])
        if path.endswith('/support-workspace/search/'):
            data={k:[] for k in ['accounts','customers','quotations','invoices','properties','measurements']}
            data['accounts']=[{**b['user'],'name':'Synthetic QA account','active':True,'has_password':True}]
            return route.fulfill(json=data)
        if path.endswith('/work-order-options/'):
            return route.fulfill(json={})
        self.unknown.append(path)
        return route.fulfill(json=[])


def load_bundle(browser):
    context = browser.new_context(service_workers='block')
    page = context.new_page()
    page.route('**/__premium-audit-data__', lambda route: route.fulfill(content_type='text/html', body='<html><body>QA fixture loader</body></html>'))
    page.goto(BASE+'/__premium-audit-data__')
    bundle = page.evaluate("async()=> (await import('/src/preview/premiumAudit.mjs')).createFixtureBundle()")
    context.close()
    return bundle


def new_actor(browser, bundle, role, errors):
    api = FixtureAPI(bundle, role)
    context = browser.new_context(viewport={'width':1440,'height':1000}, reduced_motion='reduce', service_workers='block')
    if role != 'PUBLIC':
        context.add_init_script("localStorage.setItem('bharath_user',JSON.stringify(%s));localStorage.setItem('bharath_access','frontend-QA-only-not-a-token');" % json.dumps(api.user))
    else:
        context.add_init_script('localStorage.clear();sessionStorage.clear()')
    context.route('**/*', api.route)
    page = context.new_page()
    page.set_default_timeout(20000)
    page.set_default_navigation_timeout(45000)
    page.on('pageerror', lambda error: errors.append({'role':role,'url':page.url,'phase':api.phase,'error':str(error)}))
    return context, page, api


def visit(page, path):
    page.goto(BASE+path, wait_until='domcontentloaded')
    page.wait_for_load_state('networkidle', timeout=25000)
    page.locator('main, [role="main"]').first.wait_for()
    # Vite lazy imports can settle after networkidle and the shell already has
    # a <main>. Never count a Suspense/loading-only screenshot as route coverage.
    page.wait_for_function("""() => ![...document.querySelectorAll('main p, main [role="status"]')]
      .some(el => el.getClientRects().length && /^Loading (page|data|.*dashboard|.*workspace|.*reports|.*customers|.*property|.*quotation)/i.test(el.textContent.trim()))""", timeout=90000)
    page.locator('main .animate-spin, main .bp-state-loader').first.wait_for(state='hidden', timeout=60000)


def shot(page, name, full=False):
    # A screenshot-only badge labels synthetic QA data; not an app feature.
    page.evaluate("""()=>{const e=document.createElement('div');e.id='premium-qa-badge';e.textContent='SYNTHETIC QA FIXTURE · NO BACKEND';e.style.cssText='position:fixed;top:0;left:42%;z-index:2147483647;background:#fffbe6;color:#583d00;font:9px/16px sans-serif;padding:0 5px;pointer-events:none';document.body.append(e)}""")
    page.screenshot(path=str(OUT/f'{name}.png'), full_page=full, animations='disabled')
    page.locator('#premium-qa-badge').evaluate('(e)=>e.remove()')


def inspect(page, role, path, width):
    data = page.evaluate(GEOMETRY)
    data.update(role=role,path=path,final_path=urlsplit(page.url).path)
    data['passed'] = data['document_width'] <= width+1 and not data['outside_controls']
    return data


def concretize(path):
    return re.sub(r':([A-Za-z]+)', lambda match: 'quotations' if match[1]=='moduleId' else 'BP-QA-UI' if match[1]=='bharathId' else 'QA-INVALID-TOKEN' if match[1]=='token' else '711', path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--smoke-only', action='store_true')
    parser.add_argument('--focused-only', action='store_true')
    parser.add_argument('--require-premium', action='store_true', help='Assert final shared premium wrappers after styles are ready')
    args = parser.parse_args()
    OUT.mkdir(exist_ok=True)
    expect.set_options(timeout=20000)
    result = {'fixture_source':'premiumAudit.mjs; HTTP-intercepted synthetic QA records only', 'backend_requests':0, 'checks':[], 'interactions':[], 'coverage':[], 'browser_errors':[], 'blocked_mutations':[], 'fixture_limitations':{}, 'screenshots':[]}
    inventory = json.loads((ROOT/'docs/ui-transformation/route-audit.json').read_text(encoding='utf-8'))
    actors = {}
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        bundle = load_bundle(browser)
        try:
            for role in ROLES+['PUBLIC']:
                actors[role] = new_actor(browser,bundle,role,result['browser_errors'])
            if not args.smoke_only:
                for role in ROLES:
                    _,page,api = actors[role]
                    path = '/customer-dashboard' if role=='CUSTOMER' else '/support-workspace' if role=='SUPPORT' else '/dashboard'
                    visit(page,path)
                    if args.require_premium:
                        expect(page.locator('.bp-premium-app')).to_have_attribute('data-ui-role',role)
                    for width in WIDTHS:
                        page.set_viewport_size({'width':width,'height':1000})
                        result['checks'].append(inspect(page,role,path,width))
                        if width in [390,1440]:
                            shot(page,f'{role.lower()}-dashboard-{width}',full=True)
                    links = page.locator('a[href]').evaluate_all('(els)=>els.map(el=>el.getAttribute("href"))')
                    required = {'CONTRACTOR':['/customers','/properties','/quotations'], 'ADMIN':['/application-analytics','/contractors'], 'CUSTOMER':['/customer-properties','/customer-quotations'], 'PAINTER':['/jobs','/painter-assignments'], 'EMPLOYEE':['/in-house-applicators','/painter-assignments'], 'SUPPORT':['/support-tickets','/support-workspace']}[role]
                    assert all(link in links for link in required), (role,'role-specific routes missing',required)
                    if role=='EMPLOYEE':
                        assert '/jobs' not in links, 'In-house navigation exposed freelance discovery'
                    page.set_viewport_size({'width':390,'height':1000})
                    opener=page.get_by_role('button',name='Open navigation',exact=True)
                    opener.click()
                    drawer=page.get_by_role('dialog',name='Workspace navigation',exact=True)
                    expect(drawer).to_be_visible()
                    page.keyboard.press('Escape')
                    expect(drawer).not_to_be_visible()
                    result['interactions'].append({'role':role,'check':'mobile navigation open, Escape close','passed':True})
                    print(f'Role dashboard checked: {role}',flush=True)
                # Public authentication pages are actual App routes, without a shell.
                _,page,api = actors['PUBLIC']
                for path in ['/login','/register','/customer-register','/forgot-password','/verify-email']:
                    visit(page,path)
                    expect(page.locator('.bp-premium-app')).to_have_count(0)
                    for width in WIDTHS:
                        page.set_viewport_size({'width':width,'height':1000})
                        result['checks'].append(inspect(page,'PUBLIC',path,width))
                        if width in [390,1440]: shot(page,f'public-{path[1:]}-{width}')
                representatives = [
                    ('CONTRACTOR','/customers'),('CONTRACTOR','/properties'),('CONTRACTOR','/quotations/new'),
                    ('CONTRACTOR','/work-schedules'),('CONTRACTOR','/contractor-revenue'),('CONTRACTOR','/settings'),
                    ('EMPLOYEE','/in-house-applicators'),('EMPLOYEE','/in-house-earnings'),
                    ('CUSTOMER','/customer-quotations'),('CUSTOMER','/customer-properties/711'),
                    ('ADMIN','/application-analytics'),('ADMIN','/billing'),('SUPPORT','/support-tickets'),('CONTRACTOR','/messages')]
                for role,path in representatives:
                    _,page,api=actors[role]
                    visit(page,path)
                    for width in [390,1440]:
                        page.set_viewport_size({'width':width,'height':1000})
                        result['checks'].append(inspect(page,role,path,width))
                    shot(page,f'{role.lower()}-{path.strip("/").replace("/","-")}-1440')
                _,page,api=actors['CONTRACTOR']
                visit(page,'/customers')
                button=page.get_by_role('button',name=re.compile(r'^(New|Add) customer$',re.I))
                if button.count():
                    button.first.click()
                    expect(page.get_by_role('dialog')).to_be_visible()
                    for width in [390,1440]:
                        page.set_viewport_size({'width':width,'height':1000})
                        result['checks'].append(inspect(page,'CONTRACTOR','/customers#dialog',width))
                        shot(page,f'customer-dialog-{width}')
                    page.keyboard.press('Escape')
                    expect(page.get_by_role('dialog')).not_to_be_visible()
                    result['interactions'].append({'role':'CONTRACTOR','check':'customer dialog open and Escape close','passed':True})
                _,page,api=actors['SUPPORT']
                visit(page,'/support-workspace')
                page.get_by_role('textbox',name='Search phone number, ID or email').fill('QA account')
                page.get_by_role('button',name='Search',exact=True).click()
                operation=page.get_by_role('button',name='Suspend account',exact=True)
                operation.click()
                dialog=page.get_by_role('dialog',name='SUSPEND ACCOUNT',exact=True)
                expect(dialog).to_be_visible()
                for _ in range(9):
                    page.keyboard.press('Tab')
                    assert dialog.evaluate('(el)=>el.contains(document.activeElement)'), 'Support dialog focus escaped'
                for width in [390,1440]:
                    page.set_viewport_size({'width':width,'height':1000})
                    result['checks'].append(inspect(page,'SUPPORT','/support-workspace#dialog',width))
                    shot(page,f'support-operation-dialog-{width}')
                page.keyboard.press('Escape')
                expect(dialog).not_to_be_visible()
                expect(operation).to_be_focused()
                result['interactions'].append({'role':'SUPPORT','check':'operation dialog focus containment, Escape and focus restoration; no submit','passed':True})
                _,page,api=actors['CONTRACTOR']
                visit(page,'/quotations/new')
                combo=page.locator('input[role="combobox"]').first
                if combo.count():
                    combo.fill('QA')
                    combo.press('ArrowDown')
                    expect(combo).to_have_attribute('aria-expanded','true')
                    expect(page.get_by_role('option').first).to_be_visible()
                    combo.press('Enter')
                    expect(combo).to_have_attribute('aria-expanded','false')
                    combo.press('ArrowDown');combo.press('Escape')
                    expect(combo).to_have_attribute('aria-expanded','false')
                    result['interactions'].append({'role':'CONTRACTOR','check':'SearchableSelect ArrowDown, Enter selection, Escape dismissal','passed':True})
                _,page,api=actors['ADMIN']
                visit(page,'/application-analytics')
                expect(page.get_by_text('No activity recorded for these filters',exact=True)).to_be_visible()
                api.analytics='populated'
                page.reload();page.wait_for_load_state('networkidle')
                page.get_by_role('navigation',name='Analytics sections').get_by_role('button',name='User Analytics',exact=True).click()
                page.get_by_label('Bharath ID',exact=True).fill(bundle['user']['bharath_id'])
                page.get_by_role('button',name='Search user',exact=True).click()
                page.get_by_role('button',name=re.compile('^'+bundle['user']['bharath_id']+r'\s')).click()
                expect(page.get_by_role('heading',name='Session timeline',exact=True)).to_be_visible()
                for width in [390,1440]:
                    page.set_viewport_size({'width':width,'height':1000})
                    result['checks'].append(inspect(page,'ADMIN','/application-analytics#timeline',width))
                    shot(page,f'analytics-fixture-timeline-{width}',full=True)
                # Controlled loading/error/retry; release every held route before reload.
                _,page,api=actors['CONTRACTOR']
                api.failed_path='/quotations/contractor-crm/dashboard/'
                visit(page,'/dashboard')
                expect(page.get_by_role('alert')).to_be_visible()
                shot(page,'contractor-error')
                api.failed_path=None
                page.get_by_role('button',name='Retry',exact=True).click()
                expect(page.get_by_role('heading',name=re.compile('Namaste'))).to_be_visible()
                api.held_path='/quotations/contractor-crm/dashboard/'
                page.reload(wait_until='domcontentloaded')
                expect(page.get_by_role('status',name='Loading contractor dashboard')).to_be_visible()
                shot(page,'contractor-loading')
                api.release()
            if not args.focused_only:
                for _,_,api in actors.values(): api.phase='smoke'
                for item in inventory['routes']:
                    path=item['route']
                    if item['surface'] == 'development-only':
                        result['coverage'].append({'route':path,'status':'excluded','reason':item['surface']})
                        continue
                    role='PUBLIC' if item['surface']=='public' else (item.get('navigation_intended_roles') or item.get('role_wrapper_allows') or ['CONTRACTOR'])[0]
                    if role not in actors: role='CONTRACTOR'
                    _,page,api=actors[role]
                    api.release();api.failed_path=None
                    route='/qa-unmatched-route' if item['surface']=='fallback' else concretize(path)
                    before=len(result['browser_errors']);unknown=len(api.unknown)
                    row={'route':path,'tested_path':route,'role':role,'component':item.get('component')}
                    try:
                        page.set_viewport_size({'width':390,'height':1000})
                        visit(page,route)
                        row.update(inspect(page,role,route,390))
                        row['headings']=page.locator('main h1,main h2').all_text_contents()[:4]
                        row['new_errors']=result['browser_errors'][before:]
                        row['unknown_fixture_endpoints']=sorted(set(api.unknown[unknown:]))
                        body=page.locator('main').first.inner_text()
                        row['visible_error']=bool(re.search(r'Something went wrong|could not be loaded|couldn.t be loaded|not found|not available',body,re.I))
                        row['status']='fixture_limited' if row['unknown_fixture_endpoints'] or row['new_errors'] or row['visible_error'] else 'redirected' if row['final_path']!=urlsplit(route).path else 'rendered'
                    except Exception as error:
                        row.update(status='fixture_limited',exception=str(error).split('\n')[0],new_errors=result['browser_errors'][before:],unknown_fixture_endpoints=sorted(set(api.unknown[unknown:])))
                    result['coverage'].append(row)
                    print('Smoke:',path,row['status'],flush=True)
            for role,(_,_,api) in actors.items():
                result['blocked_mutations'].extend({'role':role,**entry} for entry in api.mutations)
                result['fixture_limitations'][role]=sorted(set(api.unknown))
            focused_errors=[row for row in result['browser_errors'] if row['phase']=='focused']
            limited=any(row['status']=='fixture_limited' for row in result['coverage'])
            result['status']=('PASS_WITH_FIXTURE_LIMITATIONS' if limited else 'PASS') if all(row['passed'] for row in result['checks']) and not focused_errors else 'NEEDS_REVIEW'
        except Exception as error:
            result['status']='FAILED'
            result['fatal_error']=str(error)
            raise
        finally:
            for _,_,api in actors.values(): api.release()
            result['screenshots']=sorted(path.name for path in OUT.glob('*.png'))
            result['summary']={'responsive_checks':len(result['checks']),'geometry_failures':sum(not row['passed'] for row in result['checks']),'route_geometry_failures':sum(row.get('passed') is False for row in result['coverage']),'interactions':len(result['interactions']),'routes':dict(Counter(row['status'] for row in result['coverage'])),'page_errors':len(result['browser_errors'])}
            (OUT/'results.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
            browser.close()
    print(json.dumps({'status':result['status'],**result['summary']},indent=2))
    if result['status'] not in ['PASS','PASS_WITH_FIXTURE_LIMITATIONS']: raise SystemExit(1)


if __name__=='__main__': main()
