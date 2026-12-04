"""Prepare new inventory browser cases without replaying prior completed cases."""
import argparse
from datetime import datetime, timedelta, timezone
import hashlib
import json
from pathlib import Path
import secrets

import frappe
from frappe.utils import now_datetime
from frappe.utils.password import update_password


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--site', required=True)
    p.add_argument('--output', type=Path, required=True)
    p.add_argument('--scenario', choices=['custody','multi-visit','expired-return','procurement'], default='custody')
    p.add_argument('--prepare-purchase', action='store_true', help='Seed primary approved PO on a NEW procurement fixture, leaving receipt for browser')
    args = p.parse_args()
    if not args.site.startswith('shd-test.') or args.output.exists():
        p.error('New output and named test site required')
    if args.prepare_purchase and args.scenario != 'procurement':
        p.error('--prepare-purchase requires procurement scenario')
    frappe.init(site=args.site, sites_path='.')
    frappe.connect()
    frappe.set_user('Administrator')
    try:
        from smart_helpdesk.api import execute
        now = now_datetime()
        past, future = now-timedelta(hours=4), now+timedelta(days=5)
        key = frappe.generate_hash(length=8)
        company = 'SHD Acceptance'
        password = secrets.token_urlsafe(24)
        password_file = Path('/home/shd/.shd-inventory-'+key+'-password')
        def call(command, actor='Administrator', **payload):
            frappe.set_user(actor)
            try:
                return execute(command, payload, 'inv-'+key+'-'+frappe.generate_hash(length=16))
            finally:
                frappe.set_user('Administrator')
        def register(kind, **values):
            return call('register', record_type=kind, values=values)['name']
        roles = {'keeper':['AIS Warehouse Keeper','Stock User'],
                 'tech':['AIS Field Technician','Stock User'],
                 'manager':['AIS Service Manager','Stock Manager','Accounts User'],
                 'customer':['AIS Customer Portal']}
        if args.scenario=='procurement':
            roles['purchaser']=['AIS Purchasing','Purchase Manager','Stock User','Accounts User']
        users = {}
        for label, native_roles in roles.items():
            user = 'inv-'+label+'-'+key+'@example.invalid'
            frappe.get_doc({'doctype':'User','email':user,'first_name':'QA inventory '+label,
                'send_welcome_email':0,'user_type':'System User',
                'roles':[{'role':r} for r in native_roles]}).insert()
            update_password(user,password,logout_all_sessions=False)
            users[label]=user
        site = register('SHD Site', company=company, customer='ACC Customer A',
                        title='Inventory browser '+key,address='Synthetic isolated browser fixture')
        scope={'company':company,'customer':'ACC Customer A','site':site}
        for label in users:
            for resource in (['Service','Finance'] if label=='customer' else ['Service','Inventory','Finance'] if label=='manager' else ['Service','Inventory']):
                register('SHD Access Grant', **scope,user=users[label],resource_type=resource,
                         actions='read,operate',valid_until=str(future))
        register('SHD Contact Authority',**scope,user=users['customer'],authority='Approve Cost',
                 amount_limit=1000000,valid_from=str(past-timedelta(days=1)),valid_until=str(future))
        model='INV-QA-'+key.upper()
        eq=register('SHD Equipment',**scope,equipment_code=model,model=model,
                    serial_number='SYNTHETIC-'+key,criticality='Medium')
        agreement=register('SHD Agreement',**scope,equipment=eq,title='Inventory QA '+key,
            valid_from=str(past-timedelta(days=1)),valid_until=str(future),service_type='Repair',
            policy={'anchor':'received_at','timezone':'Asia/Ho_Chi_Minh','calendar':'24x7',
                    'response_minutes':30,'restoration_minutes':240,'pause_policy':'No pause','callback_window_hours':24})
        call('activate',record_type='SHD Agreement',name=agreement)
        register('SHD Technician',**scope,user=users['tech'],skills=['qa'],
                 available_from=str(past-timedelta(days=1)),available_until=str(future))
        register('SHD Compatibility',**scope,model=model,item='ACC-PART',evidence='Synthetic inventory QA')
        def order(label):
            req=call('receive_request',**scope,equipment=eq,subject='Inventory '+key+' '+label,
                     reported_at=str(past),received_at=str(past))['name']
            call('triage',request=req,priority='Medium',reason='Synthetic prerequisite',owner='Administrator',agreement=agreement)
            incident=frappe.db.get_value('SHD Request',req,'incident')
            wo=call('create_work_order',origin_kind='INCIDENT',origin=incident,scope_text='Inventory QA '+label)['name']
            est=call('propose_estimate',work_order_id=wo,currency='VND',expires_at=str(future),
                     lines=[{'item':'ACC-PART','quantity':'5' if args.scenario=='procurement' else '2','rate':'120'}])['name']
            call('decide_estimate',actor=users['customer'],estimate=est,
                 binding_hash=frappe.db.get_value('SHD Estimate',est,'binding_hash'),approve=True,
                 reason='Prerequisite approval via API, not browser/portal proof')
            return wo
        warehouses={}
        for label in ('Stores','Van','Reject'):
            warehouses[label]=frappe.get_doc({'doctype':'Warehouse','company':company,
                'warehouse_name':'Inv '+key+' '+label,'is_rejected_warehouse':int(label=='Reject')}).insert().name
        opening=frappe.get_doc({'doctype':'Stock Entry','company':company,'stock_entry_type':'Material Receipt',
            'items':[{'item_code':'ACC-PART','t_warehouse':warehouses['Stores'],'qty':1 if args.scenario=='procurement' else 2,'basic_rate':100},
                     {'item_code':'ACC-PART','t_warehouse':warehouses['Reject'],'qty':1,'basic_rate':100}]}).insert()
        opening.submit()
        wo=order('Procurement 5/1/4' if args.scenario=='procurement' else 'G01 full custody')
        procurement = {}
        if args.prepare_purchase:
            hold=call('reserve',actor=users['keeper'],work_order_id=wo,item='ACC-PART',
                      warehouse=warehouses['Stores'],quantity='1',expires_at=str(future))
            demand=call('create_demand',actor=users['purchaser'],work_order_id=wo,item='ACC-PART',
                        warehouse=warehouses['Stores'],quantity='5',needed_at=str(future.date()))
            mr=call('requisition',actor=users['purchaser'],demand=demand['name'])
            po=call('prepare_purchase_order',actor=users['purchaser'],demand=demand['name'],
                    supplier='ACC Supplier',rate='100',delivery_date=str(future.date()))
            approved=call('approve_purchase_order',actor=users['manager'],demand=demand['name'],
                          binding_hash=po['binding_hash'],reason='Synthetic prerequisite: independent approval of 4 missing units')
            procurement={'demand':demand['name'],'reservation':hold['name'],
                         'material_request':mr['material_request'],'purchase_order':po['purchase_order'],
                         'binding_hash':po['binding_hash'],'revision':approved['revision'],
                         'supplier':'ACC Supplier','rate':'100','allocated':'1','open_supply':'4',
                         'browser_start':'Receive 3 good + 1 rejected; no receipt seeded'}
        multi={}
        if args.scenario in ('multi-visit','expired-return'):
            call('declare_materials',actor=users['manager'],work_order_id=wo,
                 requirements=[{'item':'ACC-PART','warehouse':warehouses['Stores'],'quantity':'2'}])
            root=call('reserve',actor=users['keeper'],work_order_id=wo,item='ACC-PART',
                      warehouse=warehouses['Stores'],quantity='2',expires_at=str(future))['name']
            call('assign',actor=users['manager'],work_order_id=wo,technician=users['tech'],
                 starts_at=str(now),ends_at=str(now+timedelta(hours=4)),required_skill='qa')
            multi={'root_reservation':root,'scheduled_end':str(now+timedelta(hours=4))}
            if args.scenario=='expired-return':
                moved=call('transfer_reserved',actor=users['keeper'],reservation=root,
                           target_warehouse=warehouses['Van'],quantity='2')
                visit=call('start_visit',actor=users['tech'],work_order_id=wo,occurred_at=str(now))['name']
                use=call('consume',actor=users['tech'],reservation=moved['name'],visit=visit,quantity='1')
                call('finish_visit',actor=users['tech'],visit=visit,outcome='Prerequisite tested',
                     evidence={'synthetic':'API prerequisite, not browser proof'},occurred_at=str(now+timedelta(seconds=1)))
                call('restore',actor=users['tech'],work_order_id=wo,criteria='Prerequisite functional check',
                     measurements={'synthetic':'passed'},occurred_at=str(now+timedelta(seconds=2)))
                frappe.db.set_value('SHD Reservation',moved['name'],'expires_at',str(past))
                issue=frappe.get_doc({'doctype':'Stock Entry','company':company,'stock_entry_type':'Material Issue',
                    'items':[{'item_code':'ACC-PART','s_warehouse':warehouses['Reject'],'qty':1}]}).insert()
                multi.update({'van_reservation':moved['name'],'visit':visit,'use':use['name'],
                              'quarantine_issue_draft':issue.name,'expiry_seeded_for_boundary':str(past)})
        args.output.mkdir(parents=True)
        password_file.write_text(password,encoding='utf-8')
        password_file.chmod(0o600)
        out={'site':args.site,'key':key,'prepared_at':datetime.now(timezone.utc).isoformat(),
             'scope':scope,'model':model,'users':users,'roles':roles,'password_file':str(password_file),
             'past':str(past),'now':str(now),'future':str(future),'warehouses':warehouses,
             'G01':{'work_order':wo,'item':'ACC-PART','opening_entry':opening.name},
             'scenario':args.scenario,'G02':multi,
             'procurement':procurement,
             'limitations':['Only prerequisites seeded via API/native. Declare/reserve/transfer/consume/return must run through browser.',
                            'New scoped users and warehouses only; historical cases/users/passwords unchanged.']}
        (args.output/'scenario-inputs.json').write_text(json.dumps(out,indent=2),encoding='utf-8')
        frappe.db.commit()
        print(json.dumps({'success':True,'G01':out['G01'],'warehouses':warehouses,'users':users}))
    except Exception as error:
        frappe.db.rollback()
        print(json.dumps({'success':False,'type':type(error).__name__,'message':str(error)[:300]}))
        raise SystemExit(1) from None
    finally:
        frappe.destroy()


if __name__=='__main__':
    main()
