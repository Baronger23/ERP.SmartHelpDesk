from pathlib import Path
import json,os
os.chdir('/home/frappe/frappe-bench/sites')
import frappe
frappe.init(site='shd-test.full-dev.localhost',sites_path='.')
frappe.connect()
from smart_helpdesk.supply_queries import get_material_item_info
from smart_helpdesk.api import execute
from smart_helpdesk.demo_permissions import restrict_technicians,restrict_finance_roles
from smart_helpdesk.core import digest
from smart_helpdesk.schema import SCHEMAS
from smart_helpdesk.security import permits
from smart_helpdesk.supply_queries import READ_ROLES

root=Path('/home/frappe/.local/share/shd-permissions-ui-audit-20261212')
checks=[]
def check(name,ok):
    checks.append({'id':name,'status':'PASS' if ok else 'FAIL'})
def denied(fn):
    try:
        fn()
        return False
    except frappe.PermissionError:
        frappe.clear_messages()
        return True
try:
    frappe.set_user('Administrator')
    actors=json.loads((root/'actors-and-commands.json').read_text())['actors']
    own='1voaenknjv'
    order=frappe.get_doc('SHD Work Order',own)
    proxy=frappe._dict(doctype='SHD Reservation',work_order=own,company=order.company,customer=order.customer,site=order.site,warehouse='DEMO Kho chính - SDM')
    for actor in ['demo.tech@example.invalid','demo.manager@example.invalid','demo.keeper@example.invalid']:
        frappe.set_user(actor)
        result=get_material_item_info(own,['DEMO-FILTER-001'])
        check(actor+'-minimal-reference',len(result['items'])==1 and set(result['items'][0])=={'name','item_name','stock_uom'} and result['items'][0]['stock_uom']=='Nos')
        check(actor+'-unlinked-item-denied',denied(lambda:get_material_item_info(own,['not-a-work-order-item'])))
    for actor in [a['user'] for a in actors if a['user']!='Administrator']+['Guest']:
        frappe.set_user(actor)
        expected=bool(set(frappe.get_roles())&(READ_ROLES|{'AIS Purchasing'})) and permits(order) and permits(proxy)
        check(actor+'-reference-scope',denied(lambda:get_material_item_info(own,['DEMO-FILTER-001'])) is (not expected))
        if actor=='Guest':
            continue
        if not frappe.has_permission('Item','read'):
            from frappe.client import get_list
            try:
                rows=get_list('Item',fields=['name','last_purchase_rate','valuation_rate'],limit_page_length=10)
                safe=all(not(set(r)&{'last_purchase_rate','valuation_rate'}) for r in rows)
            except frappe.PermissionError:
                frappe.clear_messages()
                safe=True
            check(actor+'-native-select-no-price',safe)
    frappe.set_user('Administrator')
    check('technician-normalization-repeat',restrict_technicians()['count']==0)
    check('staff-normalization-repeat',restrict_finance_roles()['count']==0)
    before=json.loads((root/'preservation-before.json').read_text())
    native=['Sales Invoice','Sales Invoice Item','Payment Entry','Payment Entry Reference','Stock Entry','Stock Entry Detail','Stock Ledger Entry','GL Entry','Bin']
    after={dt:{'count':frappe.db.count(dt),'sha256':digest(frappe.get_all(dt,fields=['*'],order_by='name',limit_page_length=0))} for dt in list(SCHEMAS)+native}
    changed=[dt for dt in after if after[dt]!=before['tables'][dt]]
    auth_same=before['auth_sha256']==digest(frappe.db.sql('SELECT * FROM __Auth ORDER BY doctype,name,fieldname',as_dict=True))
    preservation={'changed_tables':changed,'expected_configuration_and_audit':['SHD Access Grant','SHD Command','SHD Event'],
        'business_tables_unchanged':set(changed)<={'SHD Access Grant','SHD Command','SHD Event'},'auth_unchanged':auth_same,
        'row_deltas':{dt:after[dt]['count']-before['tables'][dt]['count'] for dt in changed},'tables':len(after),'rows':sum(t['count'] for t in after.values())}
    check('business-data-and-auth-preserved',preservation['business_tables_unchanged'] and auth_same)
    (root/'preservation-final.json').write_text(json.dumps(preservation,indent=2))
    report={'checks':checks,'count':len(checks),'success':all(c['status']=='PASS' for c in checks),'failures':[c for c in checks if c['status']=='FAIL']}
    (root/'material-reference-regression.json').write_text(json.dumps(report,indent=2))
    print(json.dumps({'count':report['count'],'success':report['success'],'failures':report['failures'],'preservation':preservation}))
finally:
    frappe.db.rollback()
    frappe.destroy()
