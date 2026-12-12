from pathlib import Path
import json,os
os.chdir('/home/frappe/frappe-bench/sites')
import frappe
frappe.init(site='shd-test.full-dev.localhost',sites_path='.')
frappe.connect()
frappe.set_user('Administrator')
from smart_helpdesk.demo_permissions import restrict_finance_roles
from smart_helpdesk.core import digest
try:
    before=digest(frappe.db.sql('SELECT * FROM __Auth ORDER BY doctype,name,fieldname',as_dict=True))
    result=restrict_finance_roles()
    result['replay']=restrict_finance_roles()
    result['auth_unchanged']=before==digest(frappe.db.sql('SELECT * FROM __Auth ORDER BY doctype,name,fieldname',as_dict=True))
    assert result['count']==4 and result['replay']['count']==0 and result['auth_unchanged']
    frappe.db.commit()
    frappe.clear_cache()
    Path('/home/frappe/.local/share/shd-permissions-ui-audit-20261212/finance-role-fix.json').write_text(json.dumps(result,indent=2))
    print(json.dumps(result))
finally:
    frappe.db.rollback()
    frappe.destroy()
