import os,json,platform,erpnext
from pathlib import Path
os.chdir('/home/frappe/frappe-bench/sites')
import frappe
frappe.init(site='shd-test.full-dev.localhost',sites_path='.')
frappe.connect()
frappe.set_user('Administrator')
try:
    requests=frappe.get_all('SHD Request',filters={'subject':['like','[QA WORKSPACE 1212]%']},fields=['name','owner','status','site','subject','creation'])
    commands=frappe.get_all('SHD Command',filters={'actor':'demo.ops.dispatch.1@example.invalid','creation':['>=','2026-12-12 14:28:00']},fields=['name','command_type','actor','status','result','creation'])
    role_commands=frappe.get_all('SHD Command',filters={'command_type':'set_workspace_roles','creation':['>=','2026-12-12 14:20:00']},fields=['name','actor','status','result'])
    outstanding=frappe.get_all('Sales Invoice',filters={'company':'GlowUP (Demo)','docstatus':1,'outstanding_amount':['>',0],'custom_shd_work_order':['is','set']},fields=['name','outstanding_amount'],limit_page_length=1)
    report={'runtime':{'python':platform.python_version(),'frappe':frappe.__version__,'erpnext':erpnext.__version__,'mariadb':frappe.db.sql('SELECT VERSION()')[0][0]},'invoice235_docstatus':frappe.db.get_value('Sales Invoice','ACC-SINV-2026-00235','docstatus'),'test_payments_persisted':frappe.db.count('Payment Entry',{'reference_no':'SYNTHETIC-WORKSPACE-ROLLBACK'}),'requests':requests,'commands':commands,'role_commands':role_commands,'role_fixture':{'roles':frappe.get_roles('shd.workspace.qa.1212@example.invalid')},'payment_form_source':outstanding}
    Path('/mnt/e/DUT.K1N4/HTTT/Project_SmartHelpDesk_Mainternance/output/workspace-audit.json').write_text(frappe.as_json(report))
    print(frappe.as_json(report))
finally:
    frappe.db.rollback();frappe.destroy()
