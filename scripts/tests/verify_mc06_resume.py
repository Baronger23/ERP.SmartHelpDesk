"""Read-only MC06 resume preflight; compare completed fixtures to Muse 002."""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import sys

import frappe


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output',type=Path,required=True)
    args=p.parse_args()
    if args.output.exists():
        p.error('New output required')
    root=Path(__file__).resolve().parents[2]
    run=root/'docs/evidence/runs/2026-12-02-muse-c-remaining-002'
    checks=[]
    def check(name,condition):
        checks.append({'check':name,'status':'PASS' if condition else 'FAIL'})
    frappe.init(site='shd-test.final.localhost',sites_path='.')
    frappe.connect()
    try:
        frappe.set_user('Administrator')
        for label,filename in [('prep006','native-after-mc05-prep006.json'),('prep007','native-after-mc06-supp-prep007.json'),('old005','native-check-old-fixture-untouched.json')]:
            before=json.loads((run/filename).read_text(encoding='utf-8'))
            for kind,records in [('SHD Work Order',[before['work_order']]),('SHD Demand',before['demands']),
                    ('Material Request',before['native_procurement']['Material Request']),
                    ('Purchase Order',before['native_procurement']['Purchase Order']),
                    ('Purchase Receipt',before['native_procurement']['Purchase Receipt'])]:
                for old in records:
                    doc=frappe.get_doc(kind,old['name']).as_dict()
                    fields=[k for k in ('name','status','docstatus','revision','eta','quantity','details','modified','modified_by','grand_total','per_received','is_return','return_against') if k in old]
                    check(label+': '+kind+' '+old['name']+' preserved',all(str(doc.get(k))==str(old.get(k)) for k in fields))
            check(label+': receipt count unchanged',frappe.db.count('Purchase Receipt',{'custom_shd_demand':['in',[x['name'] for x in before['demands']]]})==len(before['native_procurement']['Purchase Receipt']))
            for name,oldqty in before['bins'].items():
                warehouse='Inv '+('85e11808' if label=='prep006' else '51faa76d' if label=='prep007' else '8c1856f3')+' '+name+' - SAC'
                check(label+': '+name+' stock preserved',(frappe.db.get_value('Bin',{'item_code':'ACC-PART','warehouse':warehouse},'actual_qty') or 0)==oldqty)
            for hold in before['reservations']:
                now=frappe.db.get_value('SHD Reservation',hold['name'],['status','remaining_qty','revision'],as_dict=True)
                check(label+': hold '+hold['name']+' preserved',now and all(now[k]==hold[k] for k in ('status','remaining_qty','revision')))
        check('learner request Closed',frappe.db.get_value('SHD Request','lrm5vku72r','status')=='Closed')
        check('learner WO Customer accepted',frappe.db.get_value('SHD Work Order','q5segem5qj','status')=='Customer accepted')
        invoice=frappe.db.get_value('Sales Invoice','ACC-SINV-2026-00005',['docstatus','status','grand_total','outstanding_amount'],as_dict=True)
        check('learner invoice Paid120',invoice and invoice.docstatus==1 and invoice.status=='Paid' and invoice.grand_total==120 and invoice.outstanding_amount==0)
        for name,amount in [('ACC-PAY-2026-00004',50),('ACC-PAY-2026-00005',70)]:
            check('learner '+name,frappe.db.get_value('Payment Entry',name,['docstatus','paid_amount'])==(1,amount))
        manager='inv-manager-51faa76d@example.invalid'
        frappe.set_user(manager)
        from smart_helpdesk.security import permits
        from smart_helpdesk.procurement import allocated_quantity,open_supply
        demand=frappe.get_doc('SHD Demand','grqlamov4k')
        po=frappe.get_doc('Purchase Order','PUR-ORD-2026-00007')
        check('manager still lacks PO read/write',not po.has_permission('read') and not po.has_permission('write'))
        check('manager valid Service/Inventory scopes',permits(demand,'operate') and permits(frappe.get_doc('SHD Work Order',demand.work_order),'read'))
        check('resume revision7 usable4 shortage1',demand.status=='Partially fulfilled' and demand.revision==7 and allocated_quantity(demand)==4 and demand.quantity==5)
        check('primary PO submitted and open',po.docstatus==1 and po.status not in ('Closed','Cancelled') and open_supply(demand)>0)
        check('no supplementary supply prepared',not frappe.db.exists('SHD Demand Supply',{'demand':demand.name,'link_kind':'Supplement'}))
        inp=json.loads((root/'docs/evidence/runs/2026-12-02-browser-inventory-prep-007/scenario-inputs.json').read_text(encoding='utf-8'))
        check('credential file available, not read',Path(inp['password_file']).is_file())
        sys.path.insert(0,str(root/'scripts/tests'))
        from evidence import code_reference
        result={'run_id':args.output.parent.name,'observed_at':datetime.now(timezone.utc).isoformat(),
            'layer':'native read-only handoff verification','site':'shd-test.final.localhost',
            'code_ref':code_reference(root/'apps/smart_helpdesk'),'checks':checks,
            'resume':{'work_order':demand.work_order,'demand':demand.name,'revision':demand.revision,
                'purchase_order':po.name,'status':demand.status,'usable':str(allocated_quantity(demand)),
                'open_supply':str(open_supply(demand)),'original_receipt':'MAT-PRE-2026-00006','return_receipt':'MAT-PRE-2026-00007',
                'next_action':'close_purchase_supply; do not repeat receive or return'},
            'overall_status':'PASS' if all(c['status']=='PASS' for c in checks) else 'FAIL',
            'limitations':['Read-only preparation. No browser after fix. No completed case replay; Muse resumes the still-open branch only.']}
        args.output.write_text(json.dumps(result,indent=2),encoding='utf-8')
        print(json.dumps({'status':result['overall_status'],'checks':len(checks),'failed':[c['check'] for c in checks if c['status']=='FAIL']}))
        return 0 if result['overall_status']=='PASS' else 1
    finally:
        frappe.db.rollback()
        frappe.destroy()


if __name__=='__main__':
    raise SystemExit(main())
