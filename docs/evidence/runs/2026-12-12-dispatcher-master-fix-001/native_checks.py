"""Rollback-only checks on an existing synthetic site; never recreates a site."""
import hashlib
import json
import uuid
from datetime import timedelta, datetime, timezone
from pathlib import Path

import frappe
from frappe.utils import getdate

SITE = 'shd-test.details-regression-1212.localhost'
OUT = Path(__file__).parent
checks = {}

def fingerprint():
    tables = [r[0] for r in frappe.db.sql('SHOW TABLES')]
    selected = [t for t in tables if t.startswith('tabSHD ') or t in
        ['tabBin','tabStock Entry','tabStock Ledger Entry','tabGL Entry','tabSales Invoice',
         'tabPayment Entry','tabHas Role','__Auth']]
    result = {}
    for table in selected:
        rows = frappe.db.sql('SELECT * FROM `' + table + '`',as_dict=True)
        body = '\n'.join(sorted(json.dumps(dict(r),sort_keys=True,default=str) for r in rows))
        result[table] = {'count':len(rows),'sha256':hashlib.sha256(body.encode()).hexdigest()}
    return result

def denied(label, fn):
    try:
        fn()
    except (frappe.PermissionError, frappe.ValidationError):
        frappe.clear_messages()
        checks[label] = True
    else:
        checks[label] = False

frappe.init(site=SITE,sites_path='.')
frappe.connect()
try:
    assert frappe.local.site == SITE and SITE.startswith('shd-test.')
    from smart_helpdesk.workflow_assist import master_context, triage_suggestions
    from smart_helpdesk.api import execute
    actor = 'demo.ops.dispatch.1@example.invalid'
    assert frappe.db.exists('User',actor)
    frappe.set_user(actor)
    before = fingerprint()
    sites = frappe.get_list('SHD Site',filters={'status':'Active'},fields=['name','company','customer'],limit_page_length=100)
    equipment = frappe.get_list('SHD Equipment',fields=['name','company','customer','site'],limit_page_length=1)[0]
    site = next(s for s in sites if s.name == equipment.site)
    scope = {k:site[k] for k in ['company','customer'] } | {'site':site.name}
    checks['no-native-Company-read-select'] = not any(frappe.has_permission('Company',p) for p in ['read','select'])
    checks['no-native-Customer-read-select'] = not any(frappe.has_permission('Customer',p) for p in ['read','select'])
    ctx = master_context('SHD Equipment',site.name)
    checks['equipment-inherits-site-scope'] = ctx['scope']==scope and ctx['source']=={'doctype':'SHD Site','name':site.name}
    pm = master_context('SHD PM Plan',equipment.name)
    checks['PM-inherits-equipment-scope'] = pm['scope']==scope and pm['source']['name']==equipment.name
    checks['PM-owner-current-actor'] = pm['suggested_owner']==actor and any(o['name']==actor for o in pm['owners'])
    jobs = {frappe.conf.get(k) for k in ['shd_scheduler_user','shd_report_user','shd_notification_user']}
    checks['PM-owner-excludes-job-users'] = not any(o['name'] in jobs for o in pm['owners'])
    denied('arbitrary-master-denied',lambda:master_context('User',site.name))
    denied('unbounded-source-denied',lambda:master_context('SHD Equipment','x'*141))
    for role in ['AIS Customer Portal','AIS Field Technician','AIS Warehouse Keeper']:
        candidates = frappe.get_all('Has Role',filters={'parenttype':'User','role':role},pluck='parent')
        user = next(u for u in candidates if not set(frappe.get_roles(u)) & {'AIS Dispatcher','AIS Service Manager'})
        frappe.set_user(user)
        denied('role-denied-'+role,lambda:master_context('SHD Equipment',site.name))
    frappe.set_user('Guest')
    denied('guest-denied',lambda:master_context('SHD Equipment',site.name))
    frappe.set_user(actor)
    other = next(s for s in sites if s.customer != site.customer)
    frappe.db.savepoint('master_cross_scope')
    frappe.db.sql('UPDATE `tabSHD Access Grant` SET customer=%s,site=%s WHERE user=%s AND status=%s',
                  (site.customer,site.name,actor,'Active'))
    denied('cross-customer-context-denied',lambda:master_context('SHD Equipment',other.name))
    frappe.db.rollback(save_point='master_cross_scope')
    frappe.db.savepoint('master_read_only')
    frappe.db.sql('UPDATE `tabSHD Access Grant` SET actions=%s WHERE user=%s AND status=%s',('read',actor,'Active'))
    denied('read-only-context-denied',lambda:master_context('SHD Equipment',site.name))
    denied('read-only-PM-context-denied',lambda:master_context('SHD PM Plan',equipment.name))
    frappe.db.rollback(save_point='master_read_only')
    request = frappe.get_list('SHD Request',fields=['name'],limit_page_length=1)[0].name
    hints = triage_suggestions(request)
    checks['triage-owner-regression'] = any(o['name']==actor for o in hints['owners']) and not any(o['name'] in jobs for o in hints['owners'])
    key = 'master-fix-native-'+uuid.uuid4().hex
    values = scope | {'equipment_code':'QA-MASTER-'+uuid.uuid4().hex[:10],'model':'Synthetic master form regression',
                      'serial_number':uuid.uuid4().hex}
    payload = {'record_type':'SHD Equipment','values':values}
    created = execute('register',payload,key)
    doc = frappe.get_doc('SHD Equipment',created['name'])
    checks['equipment-command-created-active'] = doc.status=='Active' and all(doc.get(k)==v for k,v in scope.items())
    count = frappe.db.count('SHD Equipment')
    checks['equipment-command-idempotent'] = execute('register',payload,key)==created and frappe.db.count('SHD Equipment')==count
    pm_scope = master_context('SHD PM Plan',doc.name)['scope']
    plan_values = pm_scope | {'equipment':doc.name,'first_due':str(getdate()+timedelta(days=1)),
        'interval_days':30,'service_owner':actor,'checklist':[{'key':'pressure','label':'Áp suất','unit':'bar','min':0,'max':10}]}
    plan_payload = {'record_type':'SHD PM Plan','values':plan_values}
    plan_key = 'master-fix-native-plan-'+uuid.uuid4().hex
    plan = execute('register',plan_payload,plan_key)
    plan_doc = frappe.get_doc('SHD PM Plan',plan['name'])
    checks['PM-command-created-draft'] = plan_doc.status=='Draft' and plan_doc.equipment==doc.name
    checks['PM-zero-threshold-kept'] = json.loads(plan_doc.checklist)[0]['min']==0
    checks['PM-command-idempotent'] = execute('register',plan_payload,plan_key)==plan
    denied('forged-company-register-denied',lambda:execute('register',{'record_type':'SHD Equipment',
        'values':values|{'company':'FORGED-COMPANY'}},'master-forged-'+uuid.uuid4().hex))
    denied('forged-PM-site-register-denied',lambda:execute('register',{'record_type':'SHD PM Plan',
        'values':plan_values|{'site':other.name,'customer':other.customer}},'master-forged-pm-'+uuid.uuid4().hex))
    frappe.db.rollback()
    after = fingerprint()
    checks['rollback-preserves-all-captured-tables'] = before==after
    report = {'site':SITE,'actor':actor,'observed_at':datetime.now(timezone.utc).isoformat(),
              'checks':checks,'count':len(checks),'success':all(checks.values()),
              'failures':[k for k,v in checks.items() if not v],'before':before,'after':after,
              'browser_fixture':{'site':site.name,'equipment':equipment.name,'scope':scope},
              'credentials_available':Path(frappe.get_site_path('private','files','operations_demo_v2_logins.json')).exists()}
    (OUT/'native.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n')
    print(json.dumps({k:v for k,v in report.items() if k not in ['checks','before','after','browser_fixture']}))
finally:
    frappe.db.rollback()
    frappe.destroy()
