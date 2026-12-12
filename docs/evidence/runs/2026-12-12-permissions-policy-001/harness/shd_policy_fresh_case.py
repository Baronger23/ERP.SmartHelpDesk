from pathlib import Path
from datetime import timedelta
import json,os,uuid
os.chdir('/home/frappe/frappe-bench/sites')
import frappe
frappe.init(site='shd-test.full-dev.localhost',sites_path='.')
frappe.connect();frappe.set_user('Administrator')
from frappe.utils import now_datetime,get_datetime
from smart_helpdesk.api import execute
from smart_helpdesk.demo import COMPANY,PART,STORE
from smart_helpdesk.core import digest,data
from smart_helpdesk.schema import SCHEMAS
root=Path('/home/frappe/.local/share/shd-permissions-policy-20261212')
def call(command,**payload):
    return execute(command,payload,'policy-fresh-'+uuid.uuid4().hex)
try:
    tables=list(SCHEMAS)+['Sales Invoice','Sales Invoice Item','Payment Entry','Payment Entry Reference','Stock Entry','Stock Entry Detail','Stock Ledger Entry','GL Entry','Bin']
    before={dt:{row.name:digest(row) for row in frappe.get_all(dt,fields=['*'],limit_page_length=0)} for dt in tables}
    (root/'before-fixture-rows.json').write_text(json.dumps(before))
    aggregate={dt:{'count':len(rows),'sha256':digest(frappe.get_all(dt,fields=['*'],order_by='name',limit_page_length=0))} for dt,rows in before.items()}
    old=json.loads((root/'preservation-before.json').read_text())
    assert old['tables']==aggregate,'Business data changed before new case'
    assert old['auth_sha256']==digest(frappe.db.sql('SELECT * FROM __Auth ORDER BY doctype,name,fieldname',as_dict=True)),'Auth changed'
    equipment=frappe.get_doc('SHD Equipment',frappe.db.get_value('SHD Equipment',{'company':COMPANY,'equipment_code':'DEMO-AIR-001'},'name'))
    scope={k:equipment.get(k) for k in ['company','customer','site']}
    profile=frappe.get_doc('SHD Technician',frappe.db.get_value('SHD Technician',{'company':COMPANY,'user':'demo.tech@example.invalid','status':'Active'},'name'))
    start=max(now_datetime()+timedelta(minutes=5),get_datetime(profile.available_from))
    for _ in range(1000):
        end=start+timedelta(minutes=30)
        if end>get_datetime(profile.available_until):
            raise ValueError('No available test slot')
        if not frappe.db.sql("SELECT name FROM `tabSHD Work Order` WHERE technician=%s AND status NOT IN ('Closed','Cancelled') AND scheduled_start<%s AND scheduled_end>%s",('demo.tech@example.invalid',end,start)):
            break
        start+=timedelta(minutes=30)
    frappe.set_user('demo.dispatch@example.invalid')
    now=now_datetime()-timedelta(seconds=10)
    req=call('receive_request',**scope,equipment=equipment.name,subject='QA phân quyền — Tech ghi tiêu hao trong Công việc',reported_at=str(now),received_at=str(now))
    agreement=frappe.db.get_value('SHD Agreement',{'company':COMPANY,'site':equipment.site,'service_type':'Repair','status':'Active'},'name')
    call('triage',request=req['name'],priority='High',reason='Ca tổng hợp mới kiểm quyền Tech, không vào kho M05',owner='demo.dispatch@example.invalid',agreement=agreement)
    wo=call('create_work_order',origin_kind='INCIDENT',origin=frappe.db.get_value('SHD Request',req['name'],'incident'),scope_text='QA phân quyền — tiêu hao vật tư ngay trong Công việc kỹ thuật')
    call('declare_materials',work_order_id=wo['name'],requirements=[{'item':PART,'warehouse':STORE,'quantity':2}])
    frappe.set_user('demo.keeper@example.invalid')
    reservation=call('reserve',work_order_id=wo['name'],item=PART,warehouse=STORE,quantity=2,expires_at=str(end+timedelta(days=1)))
    frappe.set_user('demo.dispatch@example.invalid')
    call('assign',work_order_id=wo['name'],technician='demo.tech@example.invalid',starts_at=str(start),ends_at=str(end),required_skill=data(profile.skills)[0])
    frappe.set_user('demo.tech@example.invalid')
    visit=call('start_visit',work_order_id=wo['name'],occurred_at=str(now_datetime()))
    report={'request':req['name'],'work_order':wo['name'],'reservation':reservation['name'],'visit':visit['name'],'equipment':equipment.name,'item':PART,'warehouse':STORE,'quantity':2,'actual_before':frappe.db.get_value('Bin',{'item_code':PART,'warehouse':STORE},'actual_qty'),'original_tables_unchanged_before_fixture':True,'auth_unchanged':True,'actors':['demo.dispatch@example.invalid','demo.keeper@example.invalid','demo.tech@example.invalid']}
    frappe.db.commit()
    (root/'fresh-case.json').write_text(json.dumps(report,default=str,ensure_ascii=False,indent=2))
    print(json.dumps(report,default=str,ensure_ascii=False))
finally:
    frappe.db.rollback();frappe.destroy()
