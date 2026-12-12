from pathlib import Path
import os,json
os.chdir('/home/frappe/frappe-bench/sites')
import frappe
frappe.init(site='shd-test.full-dev.localhost',sites_path='.')
frappe.connect();frappe.set_user('Administrator')
try:
    from smart_helpdesk.tests.role_permissions import run
    from smart_helpdesk.tests.workspaces import run as workspace_run,finance
    report={'policy':run()}
    frappe.set_user('Administrator');report['workspace']=workspace_run()
    frappe.set_user('Administrator');report['finance']=finance()
    Path('/home/frappe/.local/share/shd-permissions-policy-20261212/native.json').write_text(json.dumps(report,default=str,indent=2))
    print(json.dumps({k:{'count':v['count'],'success':v['success'],'failures':v.get('failures',[])} for k,v in report.items()}))
finally:
    frappe.db.rollback();frappe.destroy()
