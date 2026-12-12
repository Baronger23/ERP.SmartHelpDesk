"""Native portal acceptance and fresh browser fixtures; dedicated test sites only."""
import json
from datetime import timedelta
from decimal import Decimal
from pathlib import Path

import frappe
from frappe.utils import now_datetime

from smart_helpdesk import portal_workspace as portal
from smart_helpdesk.api import execute
from smart_helpdesk.tests import acceptance as acc


def _site():
    if not frappe.local.site.startswith('shd-test.customer-portal-'):
        raise RuntimeError('Only the dedicated customer-portal test site is allowed')


def prepare():
    _site()
    frappe.set_user('Administrator')
    from frappe.utils.password import update_password
    users = {}
    for user in (acc.CUST_A, acc.CUST_B, acc.DISPATCH):
        password = frappe.generate_hash(length=28)
        update_password(user, password, logout_all_sessions=True)
        users[user] = {'password': password}
    private = Path(frappe.get_site_path('private', 'files', 'portal_access.json'))
    private.parent.mkdir(parents=True, exist_ok=True)
    private.write_text(json.dumps({'users': users}), encoding='utf-8')
    private.chmod(0o600)
    invoice = frappe.db.get_value('Sales Invoice', {'company': acc.COMPANY, 'customer': acc.CUSTOMER_A,
        'docstatus': 0, 'custom_shd_work_order': ['is', 'set']}, 'name')
    if not invoice:
        raise RuntimeError('Fresh acceptance invoice required')
    frappe.set_user(acc.ACCOUNTING)
    doc = frappe.get_doc('Sales Invoice', invoice)
    doc.submit()
    from erpnext.accounts.doctype.payment_entry.payment_entry import get_payment_entry
    payment = get_payment_entry('Sales Invoice', invoice)
    payment.paid_amount = payment.received_amount = 50
    cash = frappe.db.get_value('Account', {'company': acc.COMPANY, 'account_type': 'Cash', 'is_group': 0})
    payment.paid_to = cash or payment.paid_to
    for ref in payment.references:
        ref.allocated_amount = 50
    payment.reference_no = 'PORTAL-PARTIAL-SYNTHETIC'
    payment.reference_date = now_datetime().date()
    payment.insert()
    payment.submit()
    frappe.set_user('Administrator')
    site_b = frappe.db.get_value('SHD Site', {'customer': acc.CUSTOMER_B}, 'name')
    scope_b = {'company': acc.COMPANY, 'customer': acc.CUSTOMER_B, 'site': site_b}
    equipment_b = execute('register', {'record_type': 'SHD Equipment', 'values': {**scope_b,
        'equipment_code': 'PORTAL-EQ-B', 'serial_number': 'PORTAL-SERIAL-B', 'model': 'PORTAL-MODEL-B'}}, frappe.generate_hash(length=20))['name']
    agreement_b = execute('register', {'record_type': 'SHD Agreement', 'values': {**scope_b,
        'title': 'Hợp đồng khách B', 'service_type': 'Repair', 'equipment': equipment_b,
        'valid_from': str(now_datetime()-timedelta(days=1)), 'valid_until': str(now_datetime()+timedelta(days=30)),
        'policy': {'anchor': 'received_at', 'timezone': 'Asia/Ho_Chi_Minh', 'calendar': '24x7',
            'response_minutes': 45, 'restoration_minutes': 180, 'pause_policy': 'No pause', 'callback_window_hours': 24}}}, frappe.generate_hash(length=20))['name']
    execute('activate', {'record_type': 'SHD Agreement', 'name': agreement_b}, frappe.generate_hash(length=20))
    frappe.db.commit()
    result = {'invoice': invoice, 'payment': payment.name, 'equipment_b': equipment_b, 'agreement_b': agreement_b}
    Path(frappe.get_site_path('private', 'files', 'portal_fixture.json')).write_text(json.dumps(result), encoding='utf-8')
    print(json.dumps(result))
    return result


def run():
    _site()
    fixtures = json.loads(Path(frappe.get_site_path('private', 'files', 'portal_fixture.json')).read_text())
    invoice = fixtures['invoice']
    checks = {}
    def expect_denial(fn):
        try:
            fn()
        except frappe.PermissionError:
            return True
        return False
    frappe.set_user(acc.CUST_A)
    rows = portal.invoices()['data']['items']
    row = next(r for r in rows if r.name == invoice)
    checks['partial_payment_native_balance'] = Decimal(row.outstanding_amount) == 70 and Decimal(row.total) == 120
    detail = portal.invoice_detail(invoice)['data']
    checks['sales_only_invoice_projection'] = set(detail) == {'name','posting_date','due_date','currency','outstanding_amount',
        'custom_shd_work_order','site','site_title','total','settled_amount','payment_status','lines'} and all('cost' not in str(k) for k in detail)
    checks['native_accounting_access_not_added'] = not frappe.has_permission('Sales Invoice', 'read') and 'Accounts User' not in frappe.get_roles()
    checks['agreement_and_equipment_lists_scoped'] = fixtures['agreement_b'] not in [r.name for r in portal.agreements()['data']['items']] and fixtures['equipment_b'] not in [r.name for r in portal.equipment_list()['data']['items']]
    checks['equipment_detail_other_customer_denied'] = expect_denial(lambda: portal.equipment_detail(fixtures['equipment_b']))
    checks['agreement_detail_other_customer_denied'] = expect_denial(lambda: portal.agreement_detail(fixtures['agreement_b']))
    checks['unknown_invoice_same_denial'] = expect_denial(lambda: portal.invoice_detail('unknown-invoice'))
    dashboard = portal.dashboard()['data']
    checks['dashboard_matches_balance'] = any(Decimal(r['outstanding']) == 70 for r in dashboard['balances'])
    frappe.set_user(acc.CUST_B)
    checks['invoice_other_customer_denied'] = expect_denial(lambda: portal.invoice_detail(invoice))
    checks['invoice_list_and_balance_other_customer_empty'] = not portal.invoices()['data']['items'] and not portal.dashboard()['data']['balances']
    frappe.set_user(acc.DISPATCH)
    checks['staff_cannot_use_customer_boundary'] = expect_denial(portal.dashboard)
    from smart_helpdesk.staff_home import home
    checks['home_destinations'] = home('Guest') == 'customer' and home(acc.CUST_A) == 'shd_portal' and home(acc.DISPATCH) == 'desk/smart-helpdesk'
    frappe.set_user('Administrator')
    grants = frappe.get_all('SHD Access Grant', filters={'user': acc.CUST_A, 'resource_type': 'Finance', 'status': 'Active'}, pluck='name')
    frappe.db.savepoint('portal_revoke')
    for name in grants:
        frappe.db.set_value('SHD Access Grant', name, 'status', 'Revoked')
    frappe.set_user(acc.CUST_A)
    checks['finance_revoke_removes_invoice_and_balance'] = not portal.invoices()['data']['items'] and not portal.dashboard()['data']['balances'] and expect_denial(lambda: portal.invoice_detail(invoice))
    frappe.set_user('Administrator')
    frappe.db.rollback(save_point='portal_revoke')
    frappe.set_user(acc.CUST_A)
    try:
        portal.invoices(offset=-1)
        checks['negative_page_refused'] = False
    except frappe.ValidationError:
        checks['negative_page_refused'] = True
    try:
        execute('receive_request', {'company': acc.COMPANY, 'customer': acc.CUSTOMER_A,
            'site': frappe.db.get_value('SHD Site', {'customer': acc.CUSTOMER_A}, 'name'),
            'subject': 'PORTAL-FUTURE-MUST-NOT-EXIST',
            'reported_at': str(now_datetime()+timedelta(minutes=5)),
            'received_at': str(now_datetime()+timedelta(minutes=5))}, 'portal-future-negative')
        checks['future_event_guard_intact'] = False
    except frappe.ValidationError:
        checks['future_event_guard_intact'] = True
    frappe.set_user('Administrator')
    checks['future_refusal_created_no_request'] = not frappe.db.exists('SHD Request', {'subject': 'PORTAL-FUTURE-MUST-NOT-EXIST'})
    report = {'scope': 'customer_portal_native', 'checks': checks, 'success': all(checks.values()), 'fixtures': fixtures}
    print(json.dumps(report))
    if not report['success']:
        raise RuntimeError('Customer portal native acceptance failed')
    return report


def reconcile_browser(request):
    _site()
    frappe.set_user('Administrator')
    from smart_helpdesk.core import data
    req = frappe.get_doc('SHD Request', request)
    wo_name = frappe.db.get_value('SHD Work Order', {'source': frappe.db.get_value('SHD Work Source', {'incident': req.incident}, 'name')}, 'name')
    wo = frappe.get_doc('SHD Work Order', wo_name)
    estimate = frappe.get_doc('SHD Estimate', wo.estimate)
    commands = frappe.get_all('SHD Command', filters={'actor': acc.CUST_A, 'status': 'Applied'}, fields=['name','command_type','result'])
    checks = {
        'request_accepted': req.status == 'Accepted',
        'work_order_accepted': wo.status == 'Customer accepted',
        'estimate_approved': estimate.status == 'Approved',
        'one_intake': sum(c.command_type == 'receive_request' and data(c.result).get('name') == request for c in commands) == 1,
        'one_cost_decision': sum(c.command_type == 'decide_estimate' and data(c.result).get('name') == estimate.name for c in commands) == 1,
        'one_acceptance_command': sum(c.command_type == 'accept_work' and data(c.result).get('name') == wo.name for c in commands) == 1,
        'one_acceptance_correct_actor': frappe.db.count('SHD Acceptance', {'work_order': wo.name, 'accepted_by': acc.CUST_A}) == 1,
        'one_request_for_subject': frappe.db.count('SHD Request', {'subject': req.subject}) == 1,
        'invoice_balance_preserved': Decimal(str(frappe.db.get_value('Sales Invoice', 'ACC-SINV-2026-00001', 'outstanding_amount'))) == 70,
    }
    result = {'scope':'customer_portal_browser_reconciliation','checks':checks,'success':all(checks.values()),
        'documents':{'request':request,'work_order':wo.name,'estimate':estimate.name}}
    print(json.dumps(result))
    if not result['success']:
        raise RuntimeError('Browser reconciliation failed')
    return result


def complete_test_setup():
    _site()
    frappe.set_user('Administrator')
    # Company, chart of accounts, users and site are already provisioned by
    # fixtures/acceptance; mark only this disposable site's app setup complete.
    for name in frappe.get_all('Installed Application', filters={'app_name':['in',['frappe','erpnext']]}, pluck='name'):
        frappe.db.set_value('Installed Application', name, 'is_setup_complete', 1)
    frappe.clear_cache(user=acc.DISPATCH)
    frappe.db.commit()
    return {'test_site': frappe.local.site, 'setup_complete': frappe.is_setup_complete()}



def http_run(port=8006):
    _site()
    import re
    import requests
    access = json.loads(Path(frappe.get_site_path('private', 'files', 'portal_access.json')).read_text())
    base = 'http://127.0.0.1:' + str(port)
    checks = {}
    def login(user):
        session = requests.Session()
        session.headers['Host'] = frappe.local.site
        response = session.post(base+'/api/method/login', json={'usr':user,'pwd':access['users'][user]['password']}, timeout=15)
        response.raise_for_status()
        page = session.get(base+'/customer', timeout=15)
        match = re.search(r'frappe.csrf_token\s*=\s*["\x27]([^"\x27]+)', page.text)
        if not match:
            raise RuntimeError('CSRF token unavailable')
        session.headers['X-Frappe-CSRF-Token'] = match.group(1)
        return session
    def call(session, method, payload=None):
        r = session.post(base+'/api/method/smart_helpdesk.'+method, json=payload or {}, timeout=15)
        return r.status_code, r.json().get('message') if r.status_code == 200 else None
    a = login(acc.CUST_A)
    for method in ('profile','dashboard','requests','agreements','equipment_list','invoices'):
        code,result = call(a,'portal_workspace.'+method)
        checks['customer_a_'+method] = code == 200 and result['contract_version'] == '1.0'
    code,result = call(a,'portal_workspace.invoice_detail',{'invoice':'ACC-SINV-2026-00001'})
    checks['a_invoice_70_json_post_csrf'] = code == 200 and Decimal(result['data']['outstanding_amount']) == 70
    agreement_a = frappe.db.get_value('SHD Agreement', {'customer':acc.CUSTOMER_A,'status':'Active'}, 'name')
    equipment_a = frappe.db.get_value('SHD Equipment', {'customer':acc.CUSTOMER_A}, 'name')
    for method,args in [('agreement_detail',{'agreement':agreement_a}),('equipment_detail',{'equipment':equipment_a})]:
        code,_ = call(a,'portal_workspace.'+method,args)
        checks['a_'+method] = code == 200
    b = login(acc.CUST_B)
    for method,args in [('invoice_detail',{'invoice':'ACC-SINV-2026-00001'}),('agreement_detail',{'agreement':agreement_a}),('equipment_detail',{'equipment':equipment_a})]:
        code,_ = call(b,'portal_workspace.'+method,args)
        checks['b_'+method+'_403'] = code == 403
    code,result=call(b,'portal_workspace.invoices')
    checks['b_invoices_empty'] = code == 200 and result['data']['items'] == [] and result['data']['balances'] == []
    staff=login(acc.DISPATCH)
    code,_=call(staff,'portal_workspace.dashboard')
    checks['staff_customer_api_403'] = code == 403
    guest=requests.Session();guest.headers['Host']=frappe.local.site
    response=guest.get(base+'/',timeout=15)
    checks['guest_home_customer_entry'] = response.status_code == 200 and 'Đăng nhập khách hàng' in response.text and 'Đăng nhập Desk' in response.text
    code,_=call(guest,'portal_workspace.dashboard')
    checks['guest_customer_api_403'] = code == 403
    for session in (a,b,staff):
        session.post(base+'/api/method/logout',json={},timeout=15)
        session.close()
    report={'scope':'customer_portal_http','checks':checks,'success':all(checks.values())}
    print(json.dumps(report))
    if not report['success']:
        raise RuntimeError('Portal HTTP checks failed')
    return report
