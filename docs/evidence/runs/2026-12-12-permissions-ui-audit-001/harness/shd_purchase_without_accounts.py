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
from smart_helpdesk.demo import COMPANY,PART,SUPPLIER,STORE
actors=['demo.keeper@example.invalid','demo.purchase@example.invalid']
report={'checks':{},'rolled_back':True}
def call(command,**payload):
    return execute(command,payload,'qa-narrow-native-'+uuid.uuid4().hex)
try:
    for actor in actors:
        user=frappe.get_doc('User',actor)
        unwanted={'Accounts User','Purchase User'} if 'AIS Warehouse Keeper' in frappe.get_roles(actor) else {'Accounts User','Stock User'}
        user.set('roles',[r for r in user.roles if r.role not in unwanted])
        user.save(ignore_permissions=True)
        frappe.clear_cache(user=actor)
    equipment=frappe.get_doc('SHD Equipment',frappe.db.get_value('SHD Equipment',{'company':COMPANY,'equipment_code':'DEMO-AIR-001'},'name'))
    scope={k:equipment.get(k) for k in ['company','customer','site']}
    now=now_datetime()-timedelta(seconds=20)
    req=call('receive_request',**scope,equipment=equipment.name,subject='QA permission purchase fresh rollback',reported_at=str(now),received_at=str(now))
    agreement=frappe.db.get_value('SHD Agreement',{'company':COMPANY,'site':equipment.site,'service_type':'Repair','status':'Active'},'name')
    call('triage',request=req['name'],priority='High',reason='Synthetic permission regression',owner='demo.dispatch@example.invalid',agreement=agreement)
    wo=call('create_work_order',origin_kind='INCIDENT',origin=frappe.db.get_value('SHD Request',req['name'],'incident'),scope_text='QA minimal purchasing and keeper native roles')
    actual=float(frappe.db.get_value('Bin',{'item_code':PART,'warehouse':STORE},'actual_qty') or 0)
    frappe.set_user('demo.purchase@example.invalid')
    demand=call('create_demand',work_order_id=wo['name'],item=PART,warehouse=STORE,quantity=actual+2,needed_at=str(now_datetime()+timedelta(days=1)))
    call('requisition',demand=demand['name'])
    po=call('prepare_purchase_order',demand=demand['name'],supplier=SUPPLIER,rate=100000,delivery_date=str((now_datetime()+timedelta(days=1)).date()))
    report['checks']['purchaser_prepare_without_accounts']=True
    frappe.set_user('demo.manager@example.invalid')
    call('approve_purchase_order',demand=demand['name'],binding_hash=po['binding_hash'],reason='QA independent approval')
    frappe.set_user('demo.keeper@example.invalid')
    value=call('receive_purchase',demand=demand['name'],accepted_quantity=2)
    report['checks']['keeper_receive_without_accounts']=frappe.db.get_value('Purchase Receipt',value['purchase_receipt'],'docstatus')==1
    for actor in actors:
        report['checks'][actor+'-no-finance-create']=not frappe.has_permission('Sales Invoice','create',user=actor) and not frappe.has_permission('Payment Entry','create',user=actor)
    report['documents']={'request':req['name'],'work_order':wo['name'],'demand':demand['name'],'purchase_order':po['purchase_order'],'purchase_receipt':value['purchase_receipt']}
    report['success']=all(report['checks'].values())
except Exception as error:
    report['success']=False
    report['error']={'type':type(error).__name__,'message':str(error)[:250]}
finally:
    frappe.db.rollback()
    for actor in actors:
        frappe.clear_cache(user=actor)
    frappe.destroy()
    Path('/home/frappe/.local/share/shd-permissions-ui-audit-20261212/purchase-no-accounts-probe.json').write_text(json.dumps(report,default=str,indent=2))
    print(json.dumps(report,default=str))
