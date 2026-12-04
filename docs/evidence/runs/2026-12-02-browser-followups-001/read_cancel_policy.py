import json
from pathlib import Path
from datetime import datetime, timezone
import frappe
frappe.init(site='shd-test.final.localhost',sites_path='.')
frappe.connect()
try:
    settings={k:frappe.db.get_single_value('Accounts Settings',k) for k in ['unlink_payment_on_cancellation_of_invoice','delete_linked_ledger_entries'] if frappe.get_meta('Accounts Settings').has_field(k)}
    source=Path('/home/shd/frappe-bench/apps/erpnext/erpnext/controllers/accounts_controller.py')
    lines=source.read_text().splitlines()
    hits=[i for i,line in enumerate(lines) if 'unlink_payment_on_cancellation_of_invoice' in line or ('un-linked' in line and 'Payment' in line) or 'def unlink_payment' in line]
    excerpt=[{'path':str(source),'line':i+1,'context':'\n'.join(lines[max(0,i-3):i+15])} for i in hits]
    out={'observed_at':datetime.now(timezone.utc).isoformat(),'settings':settings,'runtime_source':excerpt,'interpretation':'Observed native unlink behavior conflicts with R05 expectation. Custom cancel_service_invoice calls doc.cancel without explicit payment-dependency precheck. No settings/code/data changed by this diagnostic.'}
    Path('/mnt/d/PROJECT/ERP.SmartHelpDesk/docs/evidence/runs/2026-12-02-browser-followups-001/cancel-policy-diagnostic.json').write_text(json.dumps(out,indent=2))
    print(json.dumps({'settings':settings,'source_matches':len(hits)}))
finally:
    frappe.db.rollback()
    frappe.destroy()
