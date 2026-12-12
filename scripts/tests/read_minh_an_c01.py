"""Read the current Minh An C01 teaching state without advancing it."""
import argparse
from datetime import datetime,timezone
import json
from pathlib import Path
import frappe


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--manifest',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args();inputs=json.loads(args.manifest.read_text(encoding='utf-8'))
    if not inputs['site'].startswith('shd-test.') or args.output.exists():parser.error('Named test site and new evidence file required')
    frappe.init(site=inputs['site'],sites_path='.');frappe.connect()
    try:
        frappe.db.sql('SET TRANSACTION READ ONLY');frappe.set_user('Administrator');wo=inputs['work_order']
        result={'observed_at':datetime.now(timezone.utc).isoformat(),'read_only_transaction':True,'work_order':frappe.db.get_value('SHD Work Order',wo,['name','scope','status','revision','technician','estimate'],as_dict=True),'stock':{},'reservations':frappe.get_all('SHD Reservation',filters={'work_order':wo},fields=['name','warehouse','status','quantity','remaining_qty','expires_at','revision'],order_by='creation asc'),'visits':frappe.get_all('SHD Visit',filters={'work_order':wo},fields=['name','status','technician','started_at','ended_at']),'material_use':frappe.get_all('SHD Material Use',filters={'work_order':wo},fields=['name','quantity','warehouse','stock_entry']),'material_returns':frappe.get_all('SHD Material Return',filters={'work_order':wo},fields=['name','quantity','stock_entry']),'plan':frappe.get_all('SHD Material Plan Line',filters={'work_order':wo},fields=['name','item','warehouse','planned_qty','status'])}
        for label,warehouse in inputs['warehouses'].items():result['stock'][label]={'warehouse':warehouse,'actual_qty':float(frappe.db.get_value('Bin',{'item_code':inputs['item'],'warehouse':warehouse},'actual_qty') or 0)}
        result['learner_not_started']=not any(result[k] for k in ['reservations','visits','material_use','material_returns'])
        args.output.write_text(json.dumps(result,ensure_ascii=False,indent=2,default=str)+'\n',encoding='utf-8')
        print(json.dumps({'status':result['work_order']['status'],'stock':{k:v['actual_qty'] for k,v in result['stock'].items()},'learner_not_started':result['learner_not_started']}))
    finally:frappe.db.rollback();frappe.destroy()

if __name__=='__main__':main()
