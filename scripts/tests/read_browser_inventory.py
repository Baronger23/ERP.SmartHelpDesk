"""Read only isolated browser inventory fixtures and their native ledger sources."""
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
    if not inp['site'].startswith('shd-test.') or args.output.exists():p.error('Named test site and new output required')
    repo=Path(__file__).resolve().parents[2]
    frappe.init(site=inp['site'],sites_path='.')
    frappe.connect()
    try:
        wo=inp['G01']['work_order']
        holds=frappe.get_all('SHD Reservation',filters={'work_order':wo},fields=['name','status','warehouse','quantity','remaining_qty','revision','expires_at'])
        bins={label:frappe.db.get_value('Bin',{'item_code':inp['G01']['item'],'warehouse':wh},'actual_qty') or 0 for label,wh in inp['warehouses'].items()}
        sle=frappe.get_all('Stock Ledger Entry',filters={'item_code':inp['G01']['item'],'warehouse':['in',list(inp['warehouses'].values())]},fields=['name','warehouse','voucher_type','voucher_no','actual_qty','qty_after_transaction','is_cancelled'])
        def docs(kind):
            return [frappe.get_doc(kind,x.name).as_dict() for x in frappe.get_all(kind,filters={'work_order':wo},fields=['name'])]
        manifest={str(x.relative_to(repo/'apps/smart_helpdesk')):hashlib.sha256(x.read_bytes()).hexdigest() for x in sorted((repo/'apps/smart_helpdesk').rglob('*')) if x.is_file() and '__pycache__' not in x.parts and x.suffix in {'.py','.js','.json','.toml','.txt'}}
        def git(*cmd):return subprocess.check_output(['git','-c','safe.directory='+str(repo),'-C',str(repo),*cmd],stderr=subprocess.DEVNULL).decode().strip()
        out={'observed_at':datetime.now(timezone.utc).isoformat(),'site':inp['site'],'work_order':frappe.get_doc('SHD Work Order',wo).as_dict(),
             'bins':bins,'reservations':holds,'stock_ledger':sle,'uses':docs('SHD Material Use'),'returns':docs('SHD Material Return'),'visits':docs('SHD Visit'),
             'code_ref':{'base_sha':git('rev-parse','HEAD'),'branch':git('branch','--show-current'),'dirty':bool(git('status','--porcelain')),
                         'diff_sha256':hashlib.sha256(git('diff','--binary','HEAD').encode()).hexdigest(),'app_file_sha256':manifest,'app_source_sha256':hashlib.sha256(json.dumps(manifest,sort_keys=True).encode()).hexdigest()},
             'environment':{'frappe':frappe.__version__,'erpnext':__import__('erpnext').__version__}}
        entry_names={row.voucher_no for row in sle if row.voucher_type=='Stock Entry'}
        if inp.get('G02',{}).get('quarantine_issue_draft'):
            entry_names.add(inp['G02']['quarantine_issue_draft'])
        out['native_entries']=[frappe.get_doc('Stock Entry',name).as_dict() for name in sorted(entry_names)]
        out['demands']=docs('SHD Demand')
        out['allocations']=docs('SHD Supply Allocation')
        demand_ids=[x['name'] for x in out['demands']]
        out['native_procurement']={kind:[frappe.get_doc(kind,x.name).as_dict() for x in frappe.get_all(kind,
            filters={'custom_shd_demand':['in',demand_ids]},fields=['name'])] if demand_ids else []
            for kind in ('Material Request','Purchase Order','Purchase Receipt')}
        args.output.write_text(json.dumps(out,indent=2,default=str))
        print(json.dumps({'status':out['work_order']['status'],'bins':bins,'reservations':holds,'uses':len(out['uses']),'returns':len(out['returns']),'visits':len(out['visits'])},default=str))
    finally:
        frappe.db.rollback()
        frappe.destroy()

if __name__=='__main__':main()
