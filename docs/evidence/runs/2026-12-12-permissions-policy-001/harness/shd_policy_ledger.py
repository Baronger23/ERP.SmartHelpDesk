from pathlib import Path
from datetime import datetime,timezone
import json,os
os.chdir('/home/frappe/frappe-bench/sites')
import frappe
frappe.init(site='shd-test.full-dev.localhost',sites_path='.')
frappe.connect();frappe.set_user('Administrator')
from smart_helpdesk.core import digest,data
root=Path('/home/frappe/.local/share/shd-permissions-policy-20261212')
try:
    fixture=json.loads((root/'fresh-case.json').read_text())
    before=json.loads((root/'before-fixture-rows.json').read_text())
    baseline=json.loads((root/'preservation-before.json').read_text())
    added={};changed={};deleted={}
    for dt,old in before.items():
        current={row.name:digest(row) for row in frappe.get_all(dt,fields=['*'],limit_page_length=0)}
        added[dt]=sorted(set(current)-set(old))
        changed[dt]=[name for name,hash_ in old.items() if name in current and hash_!=current[name]]
        deleted[dt]=sorted(set(old)-set(current))
    uses=frappe.get_all('SHD Material Use',filters={'work_order':fixture['work_order']},fields=['name','owner','visit','reservation','item','warehouse','quantity','stock_entry'])
    use=uses[0]
    stock=frappe.get_doc('Stock Entry',use.stock_entry)
    sle=frappe.get_all('Stock Ledger Entry',filters={'voucher_type':'Stock Entry','voucher_no':stock.name},fields=['name','actual_qty','warehouse','item_code','is_cancelled'])
    gl=frappe.get_all('GL Entry',filters={'voucher_type':'Stock Entry','voucher_no':stock.name},fields=['name','debit','credit','is_cancelled'])
    receipts=[r for r in frappe.get_all('SHD Command',filters={'command_type':'consume','actor':'demo.tech@example.invalid','status':'Applied'},fields=['name','actor','status','result']) if data(r.result).get('name')==use.name]
    binrow=frappe.get_doc('Bin',{'item_code':fixture['item'],'warehouse':fixture['warehouse']})
    checks={
      'one_use':len(uses)==1 and use.quantity==1,
      'assigned_visit_reservation':use.visit==fixture['visit'] and use.reservation==fixture['reservation'],
      'tech_actor':use.owner=='demo.tech@example.invalid' and len(receipts)==1,
      'submitted_stock_issue':stock.docstatus==1 and stock.stock_entry_type=='Material Issue' and stock.custom_shd_work_order==fixture['work_order'],
      'single_stock_movement':len(sle)==1 and sle[0].actual_qty==-1 and not sle[0].is_cancelled,
      'stock_balance':binrow.actual_qty==fixture['actual_before']-1,
      'reservation_balance':frappe.db.get_value('SHD Reservation',fixture['reservation'],'remaining_qty')==1,
      'gl_balanced':len(gl)>0 and sum(r.debit-r.credit for r in gl)==0 and not any(r.is_cancelled for r in gl),
      'no_old_rows_deleted':not any(deleted.values()),
      'old_rows_unchanged_except_selected_bin':all(not names or (dt=='Bin' and names==[binrow.name]) for dt,names in changed.items()),
      'auth_unchanged':baseline['auth_sha256']==digest(frappe.db.sql('SELECT * FROM __Auth ORDER BY doctype,name,fieldname',as_dict=True)),
      'no_new_grants_or_roles':not added.get('SHD Access Grant'),
      'no_new_finance_documents':not any(added[dt] for dt in ['Sales Invoice','Sales Invoice Item','Payment Entry','Payment Entry Reference'])
    }
    report={'timestamp':datetime.now(timezone.utc).isoformat(),'checks':checks,'success':all(checks.values()),'fixture':fixture,'use':dict(use),'stock_entry':stock.name,'stock_docstatus':stock.docstatus,'stock_ledger':sle,'gl_entries':len(gl),'receipt':[r.name for r in receipts],'preservation':{'original_rows':sum(len(r) for r in before.values()),'added':{k:v for k,v in added.items() if v},'changed':{k:v for k,v in changed.items() if v},'deleted':{k:v for k,v in deleted.items() if v}}}
    (root/'ledger-preservation.json').write_text(json.dumps(report,default=str,ensure_ascii=False,indent=2))
    print(json.dumps({'success':report['success'],'checks':checks,'stock_entry':stock.name,'use':use.name,'receipt':report['receipt'],'changed':report['preservation']['changed'],'added_counts':{k:len(v) for k,v in added.items() if v}},default=str))
finally:
    frappe.db.rollback();frappe.destroy()
