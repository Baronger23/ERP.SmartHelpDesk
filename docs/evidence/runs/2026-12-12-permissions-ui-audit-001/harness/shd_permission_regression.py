from pathlib import Path
from datetime import datetime,timezone
import json,os
os.chdir('/home/frappe/frappe-bench/sites')
import frappe
frappe.init(site='shd-test.full-dev.localhost',sites_path='.')
frappe.connect()
frappe.set_user('Administrator')
from smart_helpdesk.tests import workspaces
target=Path('/home/frappe/.local/share/shd-permissions-ui-audit-20261212')
reports={}
try:
    reports['routing_roles_sources']=workspaces.run()
    frappe.set_user('Administrator')
    reports['finance']=workspaces.finance()
    reports['timestamp']=datetime.now(timezone.utc).isoformat()
    (target/'native-regression.json').write_text(json.dumps(reports,default=str,ensure_ascii=False,indent=2))
    print(json.dumps({'routing':reports['routing_roles_sources']['success'],'finance':reports['finance']['success']}))
finally:
    frappe.db.rollback()
    frappe.destroy()
