"""Isolated R02/R03/R05 prerequisites; never alter shared users or completed cases."""
import argparse
from datetime import datetime, timedelta, timezone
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
    p.add_argument('--r05-only', action='store_true')
    args = p.parse_args()
    if not args.site.startswith('shd-test.') or args.output.exists():
        p.error('Dedicated test site and new output required')
    frappe.init(site=args.site, sites_path='.')
    frappe.connect()
    frappe.set_user('Administrator')
    try:
        from smart_helpdesk.api import execute
        now = now_datetime()
        past, future = now - timedelta(hours=4), now + timedelta(days=3)
        key = frappe.generate_hash(length=8)
        company = 'SHD Acceptance'
        password = secrets.token_urlsafe(24)
        password_file = Path('/home/shd/.shd-followups-' + key + '-password')
        def call(command, actor='Administrator', **payload):
            frappe.set_user(actor)
            try:
                return execute(command, payload, 'followup-' + key + '-' + frappe.generate_hash(length=16))
            finally:
                frappe.set_user('Administrator')
        def register(kind, **values):
            return call('register', record_type=kind, values=values)['name']
        user_roles = {
            'maker': ['AIS Purchasing', 'AIS Service Manager', 'Purchase Manager', 'Stock User', 'Accounts User'],
            'checker': ['AIS Service Manager', 'Purchase Manager', 'Stock Manager', 'Accounts User'],
            'author': ['AIS Knowledge Reviewer', 'Sales User'],
            'reviewer': ['AIS Knowledge Reviewer', 'AIS Service Manager'],
            'reader_a': ['AIS Field Technician'], 'reader_b': ['AIS Field Technician'],
            'tech': ['AIS Field Technician', 'Stock User'], 'customer': ['AIS Customer Portal']}
        users = {}
        if args.r05_only:
            user_roles = {k: v for k, v in user_roles.items() if k in ('checker', 'tech', 'customer')}
        for label, roles in user_roles.items():
            user = 'followup-' + label + '-' + key + '@example.invalid'
            frappe.get_doc({'doctype': 'User', 'email': user, 'first_name': 'QA ' + label,
                'send_welcome_email': 0, 'user_type': 'System User',
                'roles': [{'role': role} for role in roles]}).insert()
            update_password(user, password, logout_all_sessions=False)
            users[label] = user
        scopes = {}
        for suffix in ('A', 'B'):
            customer = 'ACC Customer ' + suffix
            site = register('SHD Site', company=company, customer=customer,
                title='Followup ' + key + ' ' + suffix, address='Synthetic browser follow-up')
            scopes[suffix] = {'company': company, 'customer': customer, 'site': site}
        for label in users:
            scoped = scopes['B' if label == 'reader_b' else 'A']
            resources = ['Service', 'Knowledge'] if label in ('author','reviewer','reader_a','reader_b') else ['Service','Inventory','Finance']
            if label == 'tech':
                resources.append('Knowledge')
            for resource in resources:
                register('SHD Access Grant', **scoped, user=users[label], resource_type=resource,
                    actions='read,operate', valid_until=str(future))
        scoped = scopes['A']
        for authority in ('Accept','Approve Cost'):
            register('SHD Contact Authority', **scoped, user=users['customer'], authority=authority,
                amount_limit=1000000, valid_from=str(past-timedelta(days=1)), valid_until=str(future))
        model = 'QA-FOLLOWUP-' + key.upper()
        eq = register('SHD Equipment', **scoped, equipment_code=model, model=model,
            serial_number='SYNTHETIC-' + key, criticality='Medium')
        agreement = register('SHD Agreement', **scoped, equipment=eq, title='QA followup ' + key,
            valid_from=str(past-timedelta(days=1)), valid_until=str(future), service_type='Repair',
            policy={'anchor':'received_at','timezone':'Asia/Ho_Chi_Minh','calendar':'24x7',
            'response_minutes':30,'restoration_minutes':240,'pause_policy':'No pause','callback_window_hours':24})
        call('activate', record_type='SHD Agreement', name=agreement)
        register('SHD Technician', **scoped, user=users['tech'], skills=['qa'],
                 available_from=str(past-timedelta(days=1)), available_until=str(future))
        register('SHD Compatibility', **scoped, model=model, item='ACC-PART',
                 evidence='Synthetic follow-up compatibility only')
        def order(label):
            req = call('receive_request', **scoped, equipment=eq, subject='QA '+key+' '+label,
                reported_at=str(past), received_at=str(past))['name']
            call('triage', request=req, priority='Medium', reason='Synthetic prerequisites',
                 owner='Administrator', agreement=agreement)
            incident = frappe.db.get_value('SHD Request',req,'incident')
            return call('create_work_order',origin_kind='INCIDENT',origin=incident,scope_text='QA '+label)['name']
        warehouse = frappe.get_doc({'doctype':'Warehouse','company':company,
            'warehouse_name':'Followup '+key+' Stores'}).insert().name
        r02 = {}
        if not args.r05_only:
            demand_wo = order('R02 purchase maker checker')
            demand = call('create_demand',work_order_id=demand_wo,item='ACC-PART',warehouse=warehouse,
                          quantity='1',needed_at=str(future.date()))['name']
            call('requisition',demand=demand)
            supplement = call('prepare_supplementary_purchase',actor=users['maker'],demand=demand,
                expected_revision=frappe.db.get_value('SHD Demand',demand,'revision'),supplier='ACC Supplier',
                rate='100',delivery_date=str(future.date()),reason='Synthetic R02 maker/checker fixture')
            r02 = {'work_order':demand_wo,'demand':demand,'supply':supplement['name'],
                   'purchase_order':supplement['purchase_order'],'binding_hash':supplement['binding_hash']}
        # Accepted source and submitted/paid invoice are setup through real commands/native docs.
        accepted = order('R03 accepted source and R05 paid invoice')
        unaccepted = None if args.r05_only else order('R03 unaccepted source negative')
        est = call('propose_estimate',work_order_id=accepted,currency='VND',expires_at=str(future),
                   lines=[{'item':'ACC-PART','quantity':'1','rate':'120'}])['name']
        call('decide_estimate',actor=users['customer'],estimate=est,binding_hash=frappe.db.get_value('SHD Estimate',est,'binding_hash'),
             approve=True,reason='Synthetic fixture customer approval via API; not portal proof')
        opening = frappe.get_doc({'doctype':'Stock Entry','company':company,'stock_entry_type':'Material Receipt',
            'items':[{'item_code':'ACC-PART','t_warehouse':warehouse,'qty':1,'basic_rate':100}]}).insert()
        opening.submit()
        call('declare_materials',work_order_id=accepted,requirements=[{'item':'ACC-PART','warehouse':warehouse,'quantity':'1'}])
        hold = call('reserve',work_order_id=accepted,item='ACC-PART',warehouse=warehouse,quantity='1',expires_at=str(future))['name']
        call('assign',work_order_id=accepted,technician=users['tech'],starts_at=str(past),ends_at=str(now),required_skill='qa')
        visit = call('start_visit',work_order_id=accepted,occurred_at=str(past+timedelta(minutes=15)))['name']
        used = call('consume',reservation=hold,visit=visit,quantity='1')['name']
        charge = call('reconcile_charge',source_type='Material',source_name=used,item='ACC-PART',rate='120',billing_policy='Billable')['name']
        call('finish_visit',visit=visit,outcome='Synthetic repaired',evidence={'qa':'pass'},occurred_at=str(now-timedelta(hours=1)))
        call('restore',work_order_id=accepted,criteria='Synthetic stable operation',measurements={'qa':'pass'},occurred_at=str(now-timedelta(minutes=50)))
        call('accept_work',actor=users['customer'],work_order_id=accepted,evidence='Synthetic customer acceptance prerequisite via API',occurred_at=str(now-timedelta(minutes=40)))
        invoice = call('prepare_invoice',work_order_id=accepted,selling_price_list='ACC Selling VND')['name']
        si = frappe.get_doc('Sales Invoice',invoice)
        si.submit()
        from erpnext.accounts.doctype.payment_entry.payment_entry import get_payment_entry
        pe = get_payment_entry('Sales Invoice',invoice)
        pe.paid_amount = 50
        pe.received_amount = 50
        pe.paid_to = frappe.db.get_value('Account',{'company':company,'account_type':'Cash','is_group':0})
        for ref in pe.references:
            ref.allocated_amount = 50
        pe.reference_no = 'SYNTHETIC-FOLLOWUP-'+key
        pe.reference_date = now.date()
        pe.insert()
        pe.submit()
        si.reload()
        assert si.docstatus == 1 and si.outstanding_amount == 70
        if r02:
            assert frappe.db.get_value('Purchase Order',r02['purchase_order'],'docstatus') == 0
        assert frappe.db.get_value('SHD Work Order',accepted,'status') == 'Customer accepted'
        if unaccepted:
            assert frappe.db.get_value('SHD Work Order',unaccepted,'status') == 'Planned'
        original_reader_a = users.get('reader_a')
        if original_reader_a:
            users['reader_a'] = users['tech']
            user_roles['reader_a'] = user_roles['tech']
        args.output.mkdir(parents=True)
        password_file.write_text(password,encoding='utf-8')
        password_file.chmod(0o600)
        out={'site':args.site,'prepared_at':datetime.now(timezone.utc).isoformat(),'key':key,
            'users':users,'roles':user_roles,'original_reader_a':original_reader_a,'password_file':str(password_file),'scopes':scopes,
            'model':model,'past':str(past),'future':str(future),'warehouse':warehouse,
            'R02':r02,
            'R03':{'accepted_work_order':accepted,'unaccepted_work_order':unaccepted,
                   'title':'Synthetic QA lesson '+key,'source_reference':'synthetic:followup:'+key},
            'R05':{'work_order':accepted,'invoice':invoice,'payment':pe.name,'charge':charge,'total':120,'outstanding':70},
            'limitations':['Repair/SI submit/payment seeded through API/native setup; customer decisions use configured customer authority via API, not browser/portal acceptance.','Only isolated synthetic sites/users added; shared users/passwords and old completed cases unchanged.']}
        (args.output/'scenario-inputs.json').write_text(json.dumps(out,indent=2),encoding='utf-8')
        frappe.db.commit()
        print(json.dumps({'success':True,'key':key,'R02':out['R02'],'R03':out['R03'],'R05':out['R05']}))
    except Exception as error:
        frappe.db.rollback()
        print(json.dumps({'success':False,'type':type(error).__name__,'message':str(error)[:400]}))
        raise SystemExit(1) from None
    finally:
        frappe.destroy()


if __name__=='__main__':
    main()
