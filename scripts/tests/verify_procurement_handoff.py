"""Read-only preflight for fresh 5/1/4 fixtures and preservation of old cases."""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import sys

import frappe


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--inputs', type=Path, nargs=2, required=True)
    p.add_argument('--old-inputs', type=Path, required=True)
    p.add_argument('--old-before', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    args = p.parse_args()
    inputs = [json.loads(path.read_text(encoding='utf-8')) for path in args.inputs]
    if args.output.exists() or any(x['site'] != 'shd-test.final.localhost' for x in inputs):
        p.error('New output and designated final test site required')
    frappe.init(site=inputs[0]['site'], sites_path='.')
    frappe.connect()
    checks = []
    def check(name, condition):
        checks.append({'check':name,'status':'PASS' if condition else 'FAIL'})
    try:
        from erpnext.accounts.party import get_party_account
        from smart_helpdesk.core import data
        from smart_helpdesk.procurement import allocated_quantity, open_supply
        from smart_helpdesk.security import permits
        from frappe.utils import get_datetime, now_datetime
        for inp in inputs:
            frappe.set_user('Administrator')
            key, ids = inp['key'], inp['procurement']
            demand = frappe.get_doc('SHD Demand', ids['demand'])
            po = frappe.get_doc('Purchase Order', ids['purchase_order'])
            mr = frappe.get_doc('Material Request', ids['material_request'])
            wo = frappe.get_doc('SHD Work Order', inp['G01']['work_order'])
            check(key+': initial demand', demand.status == 'Ordered' and demand.revision == 5 and demand.quantity == 5)
            check(key+': 1 allocated + 4 open', allocated_quantity(demand) == 1 and open_supply(demand) == 4)
            check(key+': PO submitted 4 x 100', po.docstatus == 1 and len(po.items) == 1 and po.items[0].qty == 4 and po.items[0].rate == 100 and not po.items[0].received_qty)
            check(key+': MR submitted qty4', mr.docstatus == 1 and len(mr.items) == 1 and mr.items[0].qty == 4)
            check(key+': independent approval', po.owner == inp['users']['purchaser'] and data(demand.details)['approved_by'] == inp['users']['manager'] and po.owner != data(demand.details)['approved_by'])
            check(key+': no receipt', not frappe.db.exists('Purchase Receipt', {'custom_shd_demand': demand.name}))
            bins = {name:frappe.db.get_value('Bin', {'item_code':demand.item,'warehouse':wh}, 'actual_qty') or 0 for name, wh in inp['warehouses'].items()}
            check(key+': bins 1/0/1', bins == {'Stores':1,'Van':0,'Reject':1})
            hold = frappe.get_doc('SHD Reservation', ids['reservation'])
            check(key+': live hold1', hold.remaining_qty == 1 and hold.status == 'Held' and get_datetime(hold.expires_at) > now_datetime())
            account = get_party_account('Supplier', ids['supplier'], demand.company)
            frappe.set_user(inp['users']['keeper'])
            check(key+': minimal keeper', 'AIS Warehouse Keeper' in frappe.get_roles() and 'Stock User' in frappe.get_roles() and 'Accounts User' not in frappe.get_roles())
            check(key+': Account still denied', not frappe.has_permission('Account','read',account) and not frappe.has_permission('Account','select',account))
            check(key+': active SHD scopes', permits(wo,'read') and permits(demand,'operate') and permits(hold,'operate'))
        frappe.set_user('Administrator')
        old = json.loads(args.old_inputs.read_text(encoding='utf-8'))
        before = json.loads(args.old_before.read_text(encoding='utf-8'))
        old_demand = frappe.get_doc('SHD Demand', before['demands'][0]['name']).as_dict()
        check('old Muse demand unchanged', all(str(old_demand.get(k)) == str(before['demands'][0].get(k)) for k in ('name','status','revision','eta','modified','modified_by','details','quantity','material_request','purchase_order')))
        old_po = frappe.get_doc('Purchase Order', before['native_procurement']['Purchase Order'][0]['name'])
        check('old Muse PO remains unreceived', old_po.docstatus == 1 and not old_po.items[0].received_qty and not frappe.db.exists('Purchase Receipt',{'custom_shd_demand':old_demand['name']}))
        old_bins = {name:frappe.db.get_value('Bin', {'item_code':old['G01']['item'],'warehouse':wh},'actual_qty') or 0 for name,wh in old['warehouses'].items()}
        check('old Muse bins unchanged', old_bins == before['bins'])
        check('learner WO preserved', frappe.db.get_value('SHD Work Order','q5segem5qj','status') == 'Customer accepted')
        check('learner request preserved', frappe.db.get_value('SHD Request','lrm5vku72r','status') == 'Closed')
        si = frappe.db.get_value('Sales Invoice','ACC-SINV-2026-00005',['docstatus','status','grand_total','outstanding_amount'],as_dict=True)
        check('learner invoice Paid120 preserved', si and si.docstatus == 1 and si.status == 'Paid' and si.grand_total == 120 and si.outstanding_amount == 0)
        check('learner payments preserved', all(frappe.db.get_value('Payment Entry',name,['docstatus','paid_amount']) == (1,amount) for name,amount in [('ACC-PAY-2026-00004',50),('ACC-PAY-2026-00005',70)]))
        sys.path.insert(0,str(Path(__file__).resolve().parent))
        from evidence import code_reference
        result = {'run_id':args.output.parent.name, 'observed_at':datetime.now(timezone.utc).isoformat(),
            'layer':'native read-only preparation verification', 'site':inputs[0]['site'],
            'code_ref':code_reference(Path(__file__).resolve().parents[2]/'apps/smart_helpdesk'),
            'checks':checks, 'overall_status':'PASS' if all(x['status']=='PASS' for x in checks) else 'FAIL',
            'limitations':['Fixture preparation is not browser acceptance. No screenshots generated by native reads. No old case written.']}
        args.output.write_text(json.dumps(result,indent=2),encoding='utf-8')
        print(json.dumps({'status':result['overall_status'],'checks':len(checks),'failed':[x['check'] for x in checks if x['status']=='FAIL']}))
        return 0 if result['overall_status']=='PASS' else 1
    finally:
        frappe.db.rollback()
        frappe.destroy()


if __name__=='__main__':
    raise SystemExit(main())
