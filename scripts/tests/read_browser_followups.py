"""Read-only evidence for isolated R02/R03/R05 fixtures and source fingerprint."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess
import frappe


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--inputs',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True)
    args=p.parse_args()
    inp=json.loads(args.inputs.read_text())
    if not inp['site'].startswith('shd-test.') or args.output.exists():
        p.error('Test site and new artifact required')
    frappe.init(site=inp['site'],sites_path='.')
    frappe.connect()
    frappe.set_user('Administrator')
    try:
        repo=Path(__file__).resolve().parents[2]
        def one(dt,name,fields):
            if not name:
                return None
            return frappe.db.get_value(dt,name,fields,as_dict=True)
        r2,r3,r5=inp['R02'],inp['R03'],inp['R05']
        out={'observed_at':datetime.now(timezone.utc).isoformat(),'site':inp['site'],
            'R02':{'po':one('Purchase Order',r2.get('purchase_order'),['name','owner','docstatus','status','modified']),
                   'supply':one('SHD Demand Supply',r2.get('supply'),['name','status','revision','prepared_by','approved_by','binding_hash'])},
            'R03':{'accepted':one('SHD Work Order',r3['accepted_work_order'],['name','status']),
                'unaccepted':one('SHD Work Order',r3['unaccepted_work_order'],['name','status']),
                'lessons':frappe.get_all('SHD Knowledge',filters={'source_reference':r3['source_reference']},
                    fields=['name','status','owner','reviewed_by','lesson_work_order','model','customer','site'])},
            'R05':{'invoice':one('Sales Invoice',r5['invoice'],['name','docstatus','status','outstanding_amount','grand_total','update_stock']),
                'payment':one('Payment Entry',r5['payment'],['name','docstatus','paid_amount']),
                'charge':one('SHD Charge',r5['charge'],['name','status','sales_invoice']),
                'references':frappe.get_all('Payment Entry Reference',filters={'parent':r5['payment']},fields=['reference_name','allocated_amount']),
                'gl':frappe.get_all('GL Entry',filters={'voucher_no':['in',[r5['invoice'],r5['payment']]]},fields=['voucher_no','account','debit','credit','is_cancelled']),
                'invoice_sle_count':frappe.db.count('Stock Ledger Entry',{'voucher_no':r5['invoice']})}}
        manifest={str(f.relative_to(repo/'apps/smart_helpdesk')):hashlib.sha256(f.read_bytes()).hexdigest()
            for f in sorted((repo/'apps/smart_helpdesk').rglob('*')) if f.is_file() and '__pycache__' not in f.parts and f.suffix in {'.py','.js','.json','.toml','.txt'}}
        def git(*parts):
            return subprocess.check_output(['git','-c','safe.directory='+str(repo),'-C',str(repo),*parts],stderr=subprocess.DEVNULL).decode().strip()
        out['code_ref']={'base_sha':git('rev-parse','HEAD'),'branch':git('branch','--show-current'),'dirty':bool(git('status','--porcelain')),
            'diff_sha256':hashlib.sha256(git('diff','--binary','HEAD').encode()).hexdigest(),'app_file_sha256':manifest,
            'app_source_sha256':hashlib.sha256(json.dumps(manifest,sort_keys=True).encode()).hexdigest()}
        out['environment']={'frappe':frappe.__version__,'erpnext':__import__('erpnext').__version__}
        args.output.parent.mkdir(parents=True,exist_ok=True)
        args.output.write_text(json.dumps(out,indent=2,default=str),encoding='utf-8')
        print(json.dumps({k:out[k] for k in ('observed_at','R02','R03')},default=str))
    finally:
        frappe.db.rollback()
        frappe.destroy()


if __name__=='__main__':
    main()
