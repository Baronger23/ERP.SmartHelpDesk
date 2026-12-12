from pathlib import Path
from datetime import timedelta
import json,os,uuid
os.chdir('/home/frappe/frappe-bench/sites')
import frappe
frappe.init(site='shd-test.full-dev.localhost',sites_path='.')
frappe.connect()
frappe.set_user('Administrator')
from frappe.utils import now_datetime
from smart_helpdesk.api import execute
actor='demo.tech@example.invalid'
try:
    user=frappe.get_doc('User',actor)
    user.set('roles',[r for r in user.roles if r.role!='Stock User'])
    user.save(ignore_permissions=True)
    frappe.clear_cache(user=actor)
    work=frappe.db.get_value('SHD Work Order',{'technician':actor,'status':'In progress'},'name')
    visit=frappe.db.get_value('SHD Visit',{'work_order':work,'status':'Started'},'name')
    held=execute('reserve',{'work_order_id':work,'item':'DEMO-FILTER-001','warehouse':'DEMO Kho chính - SDM','quantity':1,'expires_at':str(now_datetime()+timedelta(days=1))},'qa-fresh-reserve-'+uuid.uuid4().hex)
    frappe.set_user(actor)
    roles=frappe.get_roles()
    result=execute('consume',{'reservation':held['name'],'visit':visit,'quantity':1},'qa-fresh-consume-'+uuid.uuid4().hex)
    report={'roles':roles,'consume_result':result,'native_stock_create':frappe.has_permission('Stock Entry','create',doc=frappe.new_doc('Stock Entry')),'bin_read':frappe.has_permission('Bin','read'),'item_read':frappe.has_permission('Item','read'),'ledger_read':frappe.has_permission('Stock Ledger Entry','read'),'success':True,'rolled_back':True}
    Path('/home/frappe/.local/share/shd-permissions-ui-audit-20261212/tech-no-stock-role-probe.json').write_text(json.dumps(report,default=str,indent=2))
    print(json.dumps(report,default=str))
finally:
    frappe.db.rollback()
    frappe.clear_cache(user=actor)
    frappe.destroy()
