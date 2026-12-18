"""Read-only role/API/route/asset checks against the updated existing site."""
import json
import platform
import re
from pathlib import Path
from datetime import datetime, timezone
from urllib.parse import urlsplit

import frappe
import erpnext
import requests

OUT = Path(__file__).resolve().parent.parent
POLICY = {
    'AIS Service Manager': {f'M{i:02}' for i in range(1, 11)},
    'AIS Dispatcher': {'M01','M02','M03','M04','M05','M06','M08','M09'},
    'AIS Warehouse Keeper': {'M05','M06'}, 'AIS Purchasing': {'M06'},
    'AIS Billing Accountant': {'M07','M08'}, 'AIS Knowledge Reviewer': {'M09'},
    'AIS Field Technician': set(), 'AIS Customer Portal': set(), 'System Manager': {'M10'},
}
checks = []

def check(label, success, **details):
    checks.append({'id':label, 'status':'PASS' if success else 'FAIL', **details})

def denied(fn):
    try:
        fn()
    except frappe.PermissionError:
        frappe.clear_messages()
        return True
    return False

frappe.init(site='shd.localhost', sites_path='.')
frappe.connect()
try:
    from smart_helpdesk import workspace_api, workspaces, tech_api
    from smart_helpdesk.schema import ROLES
    from smart_helpdesk.desk_queries import MODULES
    versions = {'python':platform.python_version(), 'frappe':frappe.__version__,
                'erpnext':erpnext.__version__, 'mariadb':frappe.db.sql('SELECT VERSION()')[0][0]}
    users = [u for u in frappe.get_all('User', filters={'enabled':1}, pluck='name')
             if u.endswith('@example.invalid') and set(frappe.get_roles(u)).intersection(ROLES)]
    coverage = {}
    for index, user in enumerate(['Guest', 'Administrator'] + users):
        frappe.set_user(user)
        roles = set(frappe.get_roles()) if user != 'Guest' else set()
        prefix = 'native-' + str(index)
        expected = ({f'M{i:02}' for i in range(1,11)} if user == 'Administrator' else
                    set().union(*(POLICY.get(role,set()) for role in roles)))
        actual = {m['id'] for m in workspace_api.modules()}
        check(prefix+'-modules', actual == expected, expected=sorted(expected), actual=sorted(actual))
        for role in roles.intersection(ROLES):
            coverage[role] = coverage.get(role, 0) + 1
        for module, _, _, doctype, _, _ in MODULES:
            if module not in expected:
                check(prefix+'-denied-'+module, denied(lambda:workspace_api.records(doctype)))
        allowed = workspaces.access()
        if allowed['ops']:
            check(prefix+'-bootstrap', {m['id'] for m in workspace_api.bootstrap()['modules']} == expected)
        else:
            check(prefix+'-bootstrap-denied', denied(workspace_api.bootstrap))
        if 'AIS Field Technician' in roles and not roles.intersection(set(ROLES)-{'AIS Field Technician','AIS Customer Portal'}):
            check(prefix+'-tech-only', allowed == {'customer':False,'tech':True,'ops':False})
            orders = frappe.get_list('SHD Work Order', fields=['name','technician'], limit_page_length=2)
            for row in orders:
                detail = tech_api.work_detail(row.name)
                check(prefix+'-assigned-'+row.name, detail['order']['technician']==user)
                check(prefix+'-no-cost-'+row.name, all(not {'unit_cost','cost_rate','valuation_rate','rate'}.intersection(r)
                    for r in detail['reservations']+detail['uses']))
            check(prefix+'-finance-source-denied', denied(lambda:tech_api.source('Sales Invoice','unavailable')))
    frappe.set_user('Administrator')
    credentials = json.loads(Path(frappe.get_site_path('private','files','operations_demo_v2_logins.json')).read_text())
    selected = {}
    for user in users:
        if user not in credentials:
            continue
        for role in set(frappe.get_roles(user)).intersection(ROLES):
            selected.setdefault(role, user)
    frappe.db.rollback()
finally:
    frappe.destroy()

BASE = 'http://127.0.0.1:8000'
asset_checks = {}

def get_page(session, path, expected=200, **details):
    response = session.get(BASE+path, timeout=30, allow_redirects=False)
    check('http-'+details.get('actor','guest')+'-'+path, response.status_code==expected,
          expected=expected, actual=response.status_code, **details)
    if response.status_code == 200:
        for ref in re.findall(r'(?:src|href)=["\']([^"\']+)["\']', response.text):
            if ref.startswith('/assets/') and ref not in asset_checks:
                asset = session.get(BASE+ref, timeout=30)
                asset_checks[ref] = {'status':asset.status_code, 'bytes':len(asset.content)}
    return response

guest = requests.Session()
guest.headers['Host'] = 'shd.localhost:8000'
get_page(guest, '/login')
get_page(guest, '/ops', 301)
get_page(guest, '/tech', 301)
login_results = []
for role, user in selected.items():
    session = requests.Session()
    session.headers['Host'] = 'shd.localhost:8000'
    login = session.post(BASE+'/api/method/login', data={'usr':user,'pwd':credentials[user]['password']}, timeout=30)
    check('login-'+role, login.status_code==200, actual=login.status_code)
    if login.status_code != 200:
        continue
    route = '/customer' if role == 'AIS Customer Portal' else '/tech' if role in {'AIS Field Technician','AIS Service Manager'} else '/ops'
    response = get_page(session, route, actor=role)
    check('shell-'+role, 'shd-workspace' in response.text or (role=='AIS Customer Portal' and 'portal' in response.text))
    token_match = re.search(r'frappe\.csrf_token\s*=\s*["\']([^"\']+)', response.text)
    if token_match:
        session.headers['X-Frappe-CSRF-Token'] = token_match.group(1)
    if role != 'AIS Customer Portal' and role != 'AIS Field Technician':
        response = get_page(session, '/ops', actor=role)
        bootstrap = session.post(BASE+'/api/method/smart_helpdesk.workspace_api.bootstrap', data={}, timeout=30)
        check('http-bootstrap-'+role, bootstrap.status_code==200, actual=bootstrap.status_code)
        if bootstrap.status_code == 200:
            module_ids = [m['id'] for m in bootstrap.json()['message']['modules']]
            for module in module_ids:
                get_page(session, '/ops?module='+module, actor=role)
    elif role == 'AIS Field Technician':
        get_page(session, '/tech?view=assistant', actor=role)
        get_page(session, '/tech?view=knowledge', actor=role)
        get_page(session, '/ops', 403, actor=role)
        denied_response = session.post(BASE+'/api/method/smart_helpdesk.workspace_api.bootstrap', data={}, timeout=30)
        check('http-tech-bootstrap-denied', denied_response.status_code==403, actual=denied_response.status_code)
    else:
        get_page(session, '/ops', 403, actor=role)
        get_page(session, '/tech', 403, actor=role)
    legacy = session.get(BASE+'/desk/smart-helpdesk', timeout=30, allow_redirects=False)
    check('legacy-'+role, legacy.status_code==303 and legacy.headers.get('Location')==route,
          actual=legacy.status_code, location=legacy.headers.get('Location'))
    session.post(BASE+'/api/method/logout', data={}, timeout=30)
    session.close()
    login_results.append(role)

for path, result in asset_checks.items():
    check('asset-'+path, result['status']==200 and result['bytes']>0,
          http_status=result['status'], bytes=result['bytes'])
report = {'observed_at':datetime.now(timezone.utc).isoformat(), 'site':'shd.localhost',
          'runtime':versions,'native_actor_count':len(users)+2,'role_coverage':coverage,
          'http_roles':login_results,'assets':asset_checks,'checks':checks,
          'count':len(checks),'failures':[r for r in checks if r['status']=='FAIL'],
          'success':all(r['status']=='PASS' for r in checks)}
(OUT/'runtime-smoke.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n')
print(json.dumps({k:v for k,v in report.items() if k not in {'checks','assets'}},ensure_ascii=False))
raise SystemExit(0 if report['success'] else 1)
