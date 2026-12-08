"""Read completed cases, supply readout and an immutable business fingerprint."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys

import frappe


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output',type=Path,required=True)
    p.add_argument('--compare',type=Path)
    args=p.parse_args()
    if args.output.exists():
        p.error('New evidence file required')
    args.output.parent.mkdir(parents=True,exist_ok=True)
    frappe.init(site='shd-test.final.localhost',sites_path='.')
    frappe.connect()
    try:
        frappe.db.sql('SET TRANSACTION READ ONLY')
        frappe.set_user('Administrator')
        state={}
        def documents(kind,filters):
            return [frappe.get_doc(kind,row.name).as_dict() for row in frappe.get_all(kind,filters=filters,fields=['name'],order_by='name')]
        orders=['h772ad5fk7','gmnc6lq6fs','grpigjgt1f']
        state['work_orders']=[frappe.get_doc('SHD Work Order',name).as_dict() for name in orders]
        for kind in ('SHD Demand','SHD Reservation','SHD Supply Allocation','SHD Demand Supply','SHD Material Use','SHD Material Return','SHD Visit'):
            state[kind]=documents(kind,{'work_order':['in',orders]})
        demands=[d['name'] for d in state['SHD Demand']]
        for kind in ('Material Request','Purchase Order','Purchase Receipt'):
            state[kind]=documents(kind,{'custom_shd_demand':['in',demands]})
        warehouses=['Inv '+key+' '+name+' - SAC' for key in ('8c1856f3','85e11808','51faa76d') for name in ('Stores','Van','Reject')]
        state['Bin']=frappe.get_all('Bin',filters={'item_code':'ACC-PART','warehouse':['in',warehouses]},fields=['name','warehouse','actual_qty','reserved_qty','ordered_qty','modified'],order_by='name')
        state['Stock Ledger Entry']=frappe.get_all('Stock Ledger Entry',filters={'item_code':'ACC-PART','warehouse':['in',warehouses]},fields=['*'],order_by='name')
        state['learner']={kind:frappe.get_doc(kind,name).as_dict() for kind,name in [('SHD Request','lrm5vku72r'),('SHD Work Order','q5segem5qj'),('Sales Invoice','ACC-SINV-2026-00005')]}
        state['learner_payments']=[frappe.get_doc('Payment Entry',name).as_dict() for name in ('ACC-PAY-2026-00004','ACC-PAY-2026-00005')]
        kinds=('SHD Command','SHD Event','SHD Material Use','SHD Material Return','SHD Visit','Material Request','Purchase Order','Purchase Receipt','Stock Entry','Stock Ledger Entry','Sales Invoice','Payment Entry')
        state['business_counts']={kind:frappe.db.count(kind) for kind in kinds}
        users=['inv-'+role+'-51faa76d@example.invalid' for role in ('keeper','purchaser','manager')]
        state['roles']={user:sorted(frappe.get_roles(user)) for user in users}
        state['grants']=frappe.get_all('SHD Access Grant',filters={'user':['in',users]},
            fields=['name','user','company','customer','site','warehouse','resource_type','actions','status','valid_until','revision','modified'],order_by='name')
        digest=hashlib.sha256(json.dumps(state,sort_keys=True,default=str).encode()).hexdigest()
        from smart_helpdesk.supply_queries import get_supply_status
        frappe.set_user('inv-purchaser-51faa76d@example.invalid')
        readout=get_supply_status(work_order_id='grpigjgt1f')['data']['demands']
        scope_denied=False
        frappe.set_user('inv-purchaser-8c1856f3@example.invalid')
        try:
            get_supply_status(work_order_id='grpigjgt1f')
        except frappe.PermissionError:
            scope_denied=True
        sys.path.insert(0,str(Path(__file__).resolve().parent))
        from evidence import code_reference
        result={'observed_at':datetime.now(timezone.utc).isoformat(),'layer':'native read-only',
            'read_only_transaction':True,'site':'shd-test.final.localhost',
            'code_ref':code_reference(Path(__file__).resolve().parents[2]/'apps/smart_helpdesk'),
            'business_state':state,'business_sha256':digest,'supply_readout':readout,
            'cross_scope_denied':scope_denied}
        if args.compare:
            before=json.loads(args.compare.read_text(encoding='utf-8'))
            result['business_unchanged']=before['business_sha256']==digest
            result['business_counts_unchanged']=before['business_state']['business_counts']==state['business_counts']
        args.output.write_text(json.dumps(result,indent=2,default=str),encoding='utf-8')
        row=readout[0]
        print(json.dumps({'accepted':row['accepted_qty'],'rejected_net':row['rejected_qty'],
            'usable':row['usable_allocated_qty'],'remaining':row['remaining_to_fulfil_qty'],
            'business_unchanged':result.get('business_unchanged'),'cross_scope_denied':scope_denied}))
    finally:
        frappe.db.rollback()
        frappe.destroy()


if __name__=='__main__':
    main()
