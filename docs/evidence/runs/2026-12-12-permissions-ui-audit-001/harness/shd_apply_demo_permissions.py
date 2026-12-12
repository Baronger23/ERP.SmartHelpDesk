from pathlib import Path
from datetime import datetime,timezone
import json,os
os.chdir('/home/frappe/frappe-bench/sites')
import frappe
frappe.init(site='shd-test.full-dev.localhost',sites_path='.')
frappe.connect()
frappe.set_user('Administrator')
from smart_helpdesk.core import digest
from smart_helpdesk.demo_permissions import restrict_technicians
try:
    auth=digest(frappe.db.sql('SELECT * FROM __Auth ORDER BY doctype,name,fieldname',as_dict=True))
    report=restrict_technicians()
    report['replay']=restrict_technicians()
    report['auth_unchanged']=auth==digest(frappe.db.sql('SELECT * FROM __Auth ORDER BY doctype,name,fieldname',as_dict=True))
    report['timestamp']=datetime.now(timezone.utc).isoformat()
    assert report['auth_unchanged'] and report['count']==17 and report['replay']['count']==0
    frappe.db.commit()
    frappe.clear_cache()
    Path('/home/frappe/.local/share/shd-permissions-ui-audit-20261212/technician-role-fix.json').write_text(json.dumps(report,ensure_ascii=False,indent=2))
    print(json.dumps({'updated_technicians':report['count'],'second_run_changes':report['replay']['count'],'auth_unchanged':report['auth_unchanged']}))
finally:
    frappe.db.rollback()
    frappe.destroy()
