"""Load the named Minh An teaching masters and C01 prerequisites on an existing test site.
Leaves reserve/transfer/assign/start/consume/return to the learner. Never resets or overwrites.
"""
import argparse
from datetime import datetime,timedelta,timezone
import json
from pathlib import Path
import secrets
import frappe
from frappe.utils import now_datetime
from frappe.utils.password import update_password


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--site',required=True)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--apply',action='store_true',help='Explicitly create NEW isolated fixture records')
    args=parser.parse_args()
    if not args.site.startswith('shd-test.'):
        parser.error('Named shd-test site required')
    manifest=args.output/'scenario-inputs.json'
    if manifest.exists():
        parser.error('Fixture already loaded: resume its manifest, do not replay or overwrite')
    fixture=Path(__file__).parent/'fixtures/c-friendly-demo.json'
    spec=json.loads(fixture.read_text(encoding='utf-8'))
    entities=spec['entities'];key=spec['dataset_key']+'-c01'
    if not args.apply:
        print(json.dumps({'status':'PREPARED_NOT_LOADED','dataset_key':key,'opening_stock':2,'planned_consumption':1,'learner_actions_not_seeded':['reserve','transfer_reserved','assign','start_visit','consume','return_unused_material']}))
        return
    args.output.mkdir(parents=True,exist_ok=True)
    frappe.init(site=args.site,sites_path='.')
    frappe.connect();frappe.set_user('Administrator')
    password_file=Path('/home/shd/.shd-minh-an-c01-password')
    credential_written=False;committed=False
    try:
        from smart_helpdesk.api import execute,catalog
        from smart_helpdesk.security import permits
        from smart_helpdesk.supply_queries import get_material_readiness_v2
        company='SHD Acceptance';now=now_datetime();future=now+timedelta(days=7)
        user_specs={
          'keeper':('minhan.lan.kho@example.invalid','Lan','Thủ kho Minh An',['AIS Warehouse Keeper','Stock User']),
          'purchasing':('minhan.hung.mua@example.invalid','Hùng','Mua hàng Minh An',['AIS Purchasing','Purchase User','Stock User']),
          'manager':('minhan.mai.quanly@example.invalid','Mai','Quản lý Minh An',['AIS Service Manager','Stock Manager']),
          'accounting':('minhan.thao.ketoan@example.invalid','Thảo','Kế toán Minh An',['AIS Billing Accountant','Accounts User']),
          'technician':('minhan.nam.ktv@example.invalid','Nam','Kỹ thuật viên Minh An',['AIS Field Technician','Stock User']),
          'customer':('minhan.linh.khach@example.invalid','Linh','Đại diện khách Minh An',['AIS Customer Portal'])}
        names={'customer':entities['customer']['label'],'item':entities['item']['code'],'supplier':entities['supplier']['label']}
        wh_labels={'central':'Minh An C01 - Kho vật tư trung tâm','vehicle':'Minh An C01 - Kho xe kỹ thuật 01','quarantine':'Minh An C01 - Kho cách ly hàng lỗi'}
        checks=[('Company',company),('Customer','ACC Customer A'),('Supplier','ACC Supplier'),('Item','ACC-PART')]
        for kind,name in checks:
            if not frappe.db.exists(kind,name):raise RuntimeError('Required test baseline missing: '+kind)
        for kind,name in [('Customer',names['customer']),('Item',names['item']),('Supplier',names['supplier'])]+[('User',row[0]) for row in user_specs.values()]:
            if frappe.db.exists(kind,name):raise RuntimeError('Refusing to overwrite existing '+kind+' '+name)
        if frappe.db.exists('SHD Equipment',{'equipment_code':entities['equipment']['code']}) or password_file.exists():
            raise RuntimeError('Minh An fixture or credential already exists: resume rather than seed again')
        for label in wh_labels.values():
            if frappe.db.exists('Warehouse',{'company':company,'warehouse_name':label}):raise RuntimeError('Warehouse already exists; refusing duplicate fixture')
        required_roles={role for row in user_specs.values() for role in row[3]}
        if any(not frappe.db.exists('Role',role) for role in required_roles):raise RuntimeError('Expected roles missing; no role definitions will be changed')
        created=[]
        def call(command,actor='Administrator',**payload):
            frappe.set_user(actor)
            try:
                result=execute(command,payload,key+'-'+frappe.generate_hash(length=16))
                created.append({'command':command,'actor':actor,'doctype':result.get('doctype'),'name':result.get('name')})
                return result
            finally:frappe.set_user('Administrator')
        def register(kind,**values):return call('register',record_type=kind,values=values)['name']
        template=frappe.db.get_value('Customer','ACC Customer A',['customer_group','territory'],as_dict=True)
        customer=frappe.get_doc({'doctype':'Customer','customer_name':names['customer'],'customer_type':'Company',**template}).insert().name
        supplier=frappe.get_doc({'doctype':'Supplier','supplier_name':names['supplier'],'supplier_type':'Company','supplier_group':frappe.db.get_value('Supplier','ACC Supplier','supplier_group')}).insert().name
        uom=entities['item']['uom_label']
        if not frappe.db.exists('UOM',uom):frappe.get_doc({'doctype':'UOM','uom_name':uom,'must_be_whole_number':1}).insert()
        item=frappe.get_doc({'doctype':'Item','item_code':names['item'],'item_name':entities['item']['label'],'item_group':frappe.db.get_value('Item','ACC-PART','item_group'),'stock_uom':uom,'is_stock_item':1,'valuation_rate':100000,'description':entities['equipment']['technical_note']}).insert().name
        password=secrets.token_urlsafe(24);users={}
        for label,(email,first,last,role_names) in user_specs.items():
            frappe.get_doc({'doctype':'User','email':email,'first_name':first,'last_name':last,'send_welcome_email':0,'user_type':'Website User' if label=='customer' else 'System User','roles':[{'role':r} for r in role_names]}).insert()
            update_password(email,password,logout_all_sessions=False);users[label]=email
        site=register('SHD Site',company=company,customer=customer,title=entities['site']['label'],address='Dữ liệu minh hoạ, không phải địa chỉ thực')
        scope={'company':company,'customer':customer,'site':site}
        warehouses={kind:frappe.get_doc({'doctype':'Warehouse','company':company,'warehouse_name':label,'is_rejected_warehouse':int(kind=='quarantine')}).insert().name for kind,label in wh_labels.items()}
        for label,user in users.items():
            resources={'keeper':['Service'],'purchasing':['Service'],'manager':['Service','Finance','Knowledge'],'accounting':['Service','Finance'],'technician':['Service','Knowledge'],'customer':['Service','Finance']}[label]
            for resource in resources:register('SHD Access Grant',**scope,user=user,resource_type=resource,actions='read,operate',valid_until=str(future))
            if label!='customer':
                for warehouse in (warehouses['central'],warehouses['vehicle']):
                    register('SHD Access Grant',**scope,user=user,warehouse=warehouse,resource_type='Inventory',actions='read,operate',valid_until=str(future))
        equipment=register('SHD Equipment',**scope,equipment_code=entities['equipment']['code'],model=entities['equipment']['model'],serial_number='MINHAN-P01-DEMO',criticality='Medium',configuration={'display_name':entities['equipment']['label'],'synthetic':True})
        register('SHD Compatibility',**scope,model=entities['equipment']['model'],item=item,evidence=entities['equipment']['technical_note'])
        agreement=register('SHD Agreement',**scope,equipment=equipment,title='Hợp đồng bảo dưỡng Minh An P-01 — Minh hoạ',valid_from=str(now-timedelta(days=1)),valid_until=str(future),service_type='Repair',policy={'anchor':'received_at','timezone':'Asia/Ho_Chi_Minh','calendar':'24x7','response_minutes':30,'restoration_minutes':240,'pause_policy':'No pause','callback_window_hours':24})
        call('activate',record_type='SHD Agreement',name=agreement)
        register('SHD Technician',**scope,user=users['technician'],skills=['bom-tuan-hoan'],available_from=str(now-timedelta(days=1)),available_until=str(future))
        for authority in ['Approve Cost','Accept']:
            register('SHD Contact Authority',**scope,user=users['customer'],authority=authority,amount_limit=1000000,valid_from=str(now-timedelta(days=1)),valid_until=str(future))
        knowledge=register('SHD Knowledge',**scope,title=entities['knowledge']['label'],model=entities['equipment']['model'],document_version='1.0',source_reference='Tài liệu minh hoạ C01 — không phải hướng dẫn sửa máy thực',effective_from=str(now),effective_until=str(future),content='Bài học quy trình minh hoạ: kiểm vật tư, bàn giao có nguồn, ghi lượng thực dùng và trả phần chưa dùng. Không dùng để hướng dẫn thao tác trên máy thực.',facts=[])
        reported=now-timedelta(minutes=5)
        request=call('receive_request',actor=users['manager'],**scope,equipment=equipment,subject='Minh An C01 — Cụm bơm P-01 cần thay gioăng',reported_at=str(reported),received_at=str(reported))['name']
        call('triage',actor=users['manager'],request=request,priority='Medium',reason='Chuẩn bị ca học C01 riêng, không phải nghiệm thu tiếp nhận trên browser',owner=users['manager'],agreement=agreement)
        incident=frappe.db.get_value('SHD Request',request,'incident')
        wo=call('create_work_order',actor=users['manager'],origin_kind='INCIDENT' if incident else 'SERVICE_REQUEST',origin=incident or request,scope_text='Minh An C01 — Thay 1 gioăng cụm bơm P-01, mang 1 gioăng dự phòng',package_key='MINH-AN-C01-P01')['name']
        call('declare_materials',actor=users['manager'],work_order_id=wo,requirements=[{'item':item,'warehouse':warehouses['central'],'quantity':'1'}])
        estimate=call('propose_estimate',actor=users['manager'],work_order_id=wo,lines=[{'item':item,'quantity':'1','rate':'150000'}],currency='VND',expires_at=str(future))['name']
        call('decide_estimate',actor=users['customer'],estimate=estimate,binding_hash=frappe.db.get_value('SHD Estimate',estimate,'binding_hash'),approve=True,reason='Duyệt điều kiện chuẩn bị ca học, không phải bằng chứng thao tác portal')
        opening=frappe.get_doc({'doctype':'Stock Entry','company':company,'stock_entry_type':'Material Receipt','custom_shd_work_order':wo,'remarks':'Nạp tồn đầu ca học Minh An C01: 1 dùng, 1 dự phòng','items':[{'item_code':item,'qty':2,'t_warehouse':warehouses['central'],'basic_rate':100000}]}).insert();opening.submit()
        native_checks=[]
        def check(name,condition):
            native_checks.append({'id':name,'success':bool(condition)})
            if not condition:raise RuntimeError('Fixture precondition failed: '+name)
        check('work_order_planned',frappe.db.get_value('SHD Work Order',wo,'status')=='Planned')
        check('no_reservations',not frappe.db.count('SHD Reservation',{'work_order':wo}))
        check('no_visits',not frappe.db.count('SHD Visit',{'work_order':wo}))
        check('no_material_use',not frappe.db.count('SHD Material Use',{'work_order':wo}))
        check('opening_2',float(frappe.db.get_value('Bin',{'item_code':item,'warehouse':warehouses['central']},'actual_qty'))==2)
        check('estimate_approved',frappe.db.get_value('SHD Estimate',estimate,'status')=='Approved')
        check('keeper_no_accounts_user','Accounts User' not in frappe.get_roles(users['keeper']))
        keeper=users['keeper'];frappe.set_user(keeper)
        available_commands={row['command'] for row in catalog()}
        check('keeper_commands',{'reserve','transfer_reserved','consume','return_unused_material'}<=available_commands)
        readiness=get_material_readiness_v2(work_order_id=wo,needed_at=now.replace(microsecond=0).isoformat()+'+07:00')
        check('keeper_can_read_c01',len(readiness['data']['items'])==1)
        check('not_reserved_yet',not readiness['data']['ready'])
        old=frappe.get_doc('SHD Work Order','q5segem5qj')
        check('keeper_denied_old_case',not permits(old,'read'))
        frappe.set_user('Administrator')
        result={'dataset_key':key,'status':'LOADED_READY_FOR_LEARNER','site':args.site,'created_at':datetime.now(timezone.utc).isoformat(),'valid_until_site_time':str(future),'scope':scope,'customer_name':entities['customer']['label'],'equipment':equipment,'equipment_code':entities['equipment']['code'],'equipment_name':entities['equipment']['label'],'item':item,'item_name':entities['item']['label'],'supplier':supplier,'warehouses':warehouses,'users':users,'roles':{k:v[3] for k,v in user_specs.items()},'credential_file':str(password_file),'request':request,'work_order':wo,'work_order_title':frappe.db.get_value('SHD Work Order',wo,'scope'),'estimate':estimate,'knowledge_draft':knowledge,'opening_stock_entry':opening.name,'opening':{'central':2,'vehicle':0,'quarantine':0,'held':0,'available':2,'planned_consumption':1,'spare_to_carry':1},'learner_actions_not_seeded':['reserve','assign','transfer_reserved','start_visit','consume','return_unused_material'],'native_checks':native_checks,'setup_commands':created,'limitations':['Only shared masters and C01 prerequisites seeded. C03 5/1/4 and C04 5-unit billing are independent future cases, not pre-created.','C01 browser writes have not run. Prerequisite estimate approval is API setup, not portal acceptance.','Roles are scoped fixture roles, not a full minimal-role certification.','Do not replay loader or completed old cases; continue using this manifest.']}
        password_file.write_text(password,encoding='utf-8');password_file.chmod(0o600);credential_written=True;password=None
        frappe.db.commit();committed=True
        manifest.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
        print(json.dumps({'status':result['status'],'work_order':wo,'work_order_title':result['work_order_title'],'item':item,'warehouses':warehouses,'keeper':keeper,'native_checks':len(native_checks)},ensure_ascii=False))
    except Exception as error:
        frappe.db.rollback()
        if credential_written and not committed:password_file.unlink(missing_ok=True)
        print(json.dumps({'status':'ERROR','type':type(error).__name__,'message':str(error)[:300],'committed':committed}))
        raise SystemExit(1) from None
    finally:frappe.destroy()

if __name__=='__main__':main()
