from pathlib import Path
import hashlib,json,os
os.chdir('/home/frappe/frappe-bench/sites')
import frappe
frappe.init(site='shd-test.full-dev.localhost',sites_path='.');frappe.connect();frappe.set_user('Administrator')
from smart_helpdesk.install import sync_customer_portal_role,sync_workspace
from smart_helpdesk.core import digest
work=Path('/home/frappe/.local/share/shd-portal-pull-20261212');work.mkdir(parents=True,exist_ok=True)
before={'desk_access':frappe.db.get_value('Role','AIS Customer Portal','desk_access'),'customer_types':frappe.get_all('User',filters={'name':['in',['demo.customer.a@example.invalid','demo.ops.customer.01@example.invalid','demo.manager@example.invalid']]},fields=['name','user_type'])}
auth=digest(frappe.db.sql('SELECT * FROM __Auth ORDER BY doctype,name,fieldname',as_dict=True))
changed=sync_customer_portal_role();sync_workspace();frappe.db.commit();frappe.clear_cache()
from smart_helpdesk.staff_home import home
actors=['Guest','demo.customer.a@example.invalid','demo.ops.customer.01@example.invalid','demo.manager@example.invalid','demo.tech@example.invalid','Administrator']
result={'site':frappe.local.site,'before':before,'role_changed':changed,'after':{'desk_access':frappe.db.get_value('Role','AIS Customer Portal','desk_access'),'customer_types':frappe.get_all('User',filters={'name':['in',actors]},fields=['name','user_type'])},'home':{actor:home(actor) for actor in actors},'auth_unchanged':auth==digest(frappe.db.sql('SELECT * FROM __Auth ORDER BY doctype,name,fieldname',as_dict=True))}
(work/'role-and-routing.json').write_text(json.dumps(result,ensure_ascii=False,indent=2));print(json.dumps(result,ensure_ascii=False));frappe.destroy()