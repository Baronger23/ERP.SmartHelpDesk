from pathlib import Path
from datetime import datetime, timezone
import json, os, sys, uuid
os.chdir('/home/frappe/frappe-bench/sites')
import frappe
frappe.init(site='shd-test.full-dev.localhost',sites_path='.')
frappe.connect()
from smart_helpdesk import workspace_api, workspaces, security, tech_api
from smart_helpdesk.api import execute, catalog, handlers
from smart_helpdesk.schema import SCHEMAS, ROLES
from smart_helpdesk.core import read
from smart_helpdesk import supply_queries, portal_workspace

private=Path('/home/frappe/.local/share/shd-permissions-policy-20261212')
label=sys.argv[1] if len(sys.argv)>1 else 'before'
cases=[]
def check(case, expected, actual, actor=None, documents=None):
    cases.append({'id':case,'actor':actor or frappe.session.user,'expected':expected,'actual':actual,
        'status':'PASS' if expected==actual else 'FAIL','document_ids':documents or []})
def denial(fn):
    try:
        fn()
        return 'ALLOWED'
    except frappe.PermissionError:
        frappe.clear_messages()
        return 'DENIED'
    except Exception as e:
        frappe.clear_messages()
        return type(e).__name__
def save():
    report={'timestamp':datetime.now(timezone.utc).isoformat(),'site':frappe.local.site,'label':label,
        'cases':cases,'total':len(cases),'passed':sum(c['status']=='PASS' for c in cases),
        'failed':sum(c['status']=='FAIL' for c in cases)}
    (private/('native-'+label+'.json')).write_text(json.dumps(report,ensure_ascii=False,default=str,indent=2))
    return report
try:
    frappe.set_user('Administrator')
    actor_rows=json.loads((private/'actors-and-commands.json').read_text())['actors']
    actors=['Guest']+[a['user'] for a in actor_rows]
    handler_map=handlers()
    # Real installed roles and grants for every enabled AIS user. Unauthorized
    # command calls must stop before malformed payload validation or receipts.
    for actor in actors:
        frappe.set_user(actor)
        roles=set(frappe.get_roles())
        allowed={name for name,h in handler_map.items() if actor=='Administrator' or h.allowed_roles&roles}
        actual={row['command'] for row in catalog()}
        check('catalog-roles',sorted(allowed),sorted(actual))
        for name in sorted(set(handler_map)-allowed):
            check('command-denied-'+name,'DENIED',denial(lambda:execute(name,{},'qa-permission-'+uuid.uuid4().hex)))
        if actor=='Guest':
            check('guest-bootstrap','DENIED',denial(workspace_api.bootstrap))
            continue
        if workspaces.access()['ops'] or workspaces.access()['tech']:
            for dt in SCHEMAS:
                if not frappe.has_permission(dt,'read'):
                    check('native-list-no-read-'+dt,'DENIED',denial(lambda:frappe.get_list(dt,fields=['name'],limit_page_length=1)))
                    continue
                rows=frappe.get_list(dt,fields=['name'],limit_page_length=100)
                mismatches=[r.name for r in rows if not security.permits(frappe.get_doc(dt,r.name))]
                check('native-list-scope-'+dt,[],mismatches)
            ids={x['id'] for x in workspace_api.modules()}
            for module in workspace_api.MODULES:
                key,_,page,dt,_,_=module
                if key not in ids:
                    check('module-source-denied-'+key,'DENIED',denial(lambda:workspace_api.records(dt)))
            check('arbitrary-user-source','DENIED',denial(lambda:workspace_api.records('User')))
            check('arbitrary-file-source','DENIED',denial(lambda:workspace_api.records('File')))
            if actor!='Administrator' and 'System Manager' not in roles:
                check('role-admin-denied','DENIED',denial(workspace_api.users))
        else:
            check('customer-bootstrap-denied','DENIED',denial(workspace_api.bootstrap))
            check('customer-internal-records-denied','DENIED',denial(lambda:workspace_api.records('SHD Work Order')))
        if workspaces.access()['ops'] and actor!='Administrator':
            check('staff-customer-api-denied','DENIED',denial(portal_workspace.dashboard))
        if actor!='Administrator' and not roles & {'AIS Service Manager','AIS Billing Accountant'}:
            for dt in ['Sales Invoice','Payment Entry','Purchase Invoice']:
                check('native-finance-create-denied-'+dt,False,bool(frappe.has_permission(dt,'create')))
        if actor!='Administrator' and 'AIS Service Manager' not in roles:
            for dt in ['SHD Access Grant','SHD Agreement','SHD Contact Authority']:
                check('master-admin-denied-'+dt,'DENIED',denial(lambda:execute('register',{'record_type':dt,'values':{}},'qa-master-'+uuid.uuid4().hex)))
        save()

    frappe.set_user('Administrator')
    all_work=frappe.get_all('SHD Work Order',fields=['name','company','customer','site','technician','status'],limit_page_length=0)
    all_stock=frappe.get_all('Stock Entry',fields=['name','custom_shd_work_order'],limit_page_length=0)
    from smart_helpdesk.schema import SENSITIVE, INTERNAL
    # Explicit technician acceptance independent of the command role catalog.
    techs=[a['user'] for a in actor_rows if 'AIS Field Technician' in a['roles'] and 'AIS Service Manager' not in a['roles']]
    for actor in techs:
        frappe.set_user(actor)
        others=[w for w in all_work if w.technician!=actor]
        own=[w for w in all_work if w.technician==actor]
        if others:
            doc=others[0]
            check('tech-other-wo-read','DENIED',denial(lambda:tech_api.source('SHD Work Order',doc.name)),documents=[doc.name])
            check('tech-other-wo-stock-read','DENIED',denial(lambda:supply_queries.material_readiness_v2(doc.name,'2026-12-13T12:00:00+07:00')),documents=[doc.name])
        for cmd in ['reserve','release_reservation','transfer_reserved','return_unused_material','create_stock_count','review_stock_reconciliation','receive_purchase','prepare_purchase_order','prepare_invoice','set_workspace_roles']:
            check('tech-management-command-'+cmd,'DENIED',denial(lambda:execute(cmd,{},'qa-tech-management-'+uuid.uuid4().hex)))
        for dt in ['SHD Estimate','SHD Charge','SHD KPI Snapshot','SHD Access Grant','SHD Command']:
            check('tech-sensitive-list-'+dt,[],[r.name for r in frappe.get_list(dt,fields=['name'],limit_page_length=10)] if frappe.has_permission(dt,'read') else [])
        used=frappe.get_list('SHD Material Use',fields=['name'],limit_page_length=1)
        if used:
            projection=tech_api.source('SHD Material Use',used[0].name)
            check('tech-material-cost-hidden',False,'unit_cost' in projection['doc'])
        sample=next((s for s in all_stock if any(w.name==s.custom_shd_work_order for w in own)),None)
        if sample:
            check('tech-native-stock-cost-denied','DENIED',denial(lambda:frappe.get_doc('Stock Entry',sample.name).check_permission('read')))
        fresh=frappe.new_doc('Stock Entry')
        check('tech-untagged-native-stock-create',False,bool(frappe.has_permission('Stock Entry','create',doc=fresh)))
        check('tech-bin-valuation-read',False,bool(frappe.has_permission('Bin','read')))
        check('tech-item-price-read',False,bool(frappe.has_permission('Item','read')))
        check('tech-stock-ledger-read',False,bool(frappe.has_permission('Stock Ledger Entry','read')))
        save()
    for info in actor_rows:
        actor=info['user']
        if actor=='Administrator':
            continue
        companies={g['company'] for g in security.grants(actor)}
        foreign=next((w for w in all_work if w.company not in companies),None)
        if foreign:
            frappe.set_user(actor)
            check('cross-company-native-source','DENIED',denial(lambda:frappe.get_doc('SHD Work Order',foreign.name).check_permission('read')),documents=[foreign.name])
            check('cross-company-stock-read','DENIED',denial(lambda:supply_queries.material_readiness_v2(foreign.name,'2026-12-13T12:00:00+07:00')),documents=[foreign.name])
    # Revoked/expired/read-only and warehouse changes exist only inside this
    # MariaDB transaction and are rolled back after each case.
    actor='demo.tech@example.invalid'
    frappe.set_user('Administrator')
    own=next((w for w in all_work if w.technician==actor),None)
    if own:
        for scenario,values in [('revoked',{'status':'Revoked'}),('expired',{'valid_until':'2000-01-01 00:00:00'}),('read-only',{'actions':'read'})]:
            frappe.db.savepoint('qa_scope')
            for name in frappe.get_all('SHD Access Grant',filters={'user':actor},pluck='name'):
                frappe.db.set_value('SHD Access Grant',name,values)
            frappe.set_user(actor)
            action='operate' if scenario=='read-only' else 'read'
            check('tech-grant-'+scenario,'DENIED',denial(lambda:security.require(frappe.get_doc('SHD Work Order',own.name),action)),documents=[own.name])
            frappe.set_user('Administrator')
            frappe.db.rollback(save_point='qa_scope')
        frappe.db.savepoint('qa_inventory_scope')
        for name in frappe.get_all('SHD Access Grant',filters={'user':actor,'resource_type':'Inventory','status':'Active'},pluck='name'):
            frappe.db.set_value('SHD Access Grant',name,{'warehouse':'DEMO Kho chính - SDM','actions':'read'})
        frappe.set_user(actor)
        proxy=frappe._dict(doctype='SHD Reservation',company=own.company,customer=own.customer,site=own.site,work_order=own.name,warehouse='DEMO Kho chính - SDM')
        check('tech-inventory-read-only-operate','DENIED',denial(lambda:security.require(proxy,'operate')))
        proxy.warehouse='DEMO Kho cách ly - SDM'
        check('tech-inventory-other-warehouse','DENIED',denial(lambda:security.require(proxy,'read')))
        frappe.set_user('Administrator')
        frappe.db.rollback(save_point='qa_inventory_scope')
    report=save()
    print(json.dumps({'total':report['total'],'passed':report['passed'],'failed':report['failed'],'failures':[c for c in cases if c['status']=='FAIL']},ensure_ascii=False,default=str))
finally:
    frappe.db.rollback()
    frappe.destroy()
