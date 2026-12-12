from pathlib import Path
from datetime import datetime,timezone
import os,json
os.chdir('/home/frappe/frappe-bench/sites')
import frappe
frappe.init(site='shd-test.full-dev.localhost',sites_path='.')
frappe.connect()
frappe.set_user('Administrator')
from smart_helpdesk.install import sync_application_page_roles
from smart_helpdesk import workspaces,workspace_api,tech_api
try:
    changes=sync_application_page_roles()
    second=sync_application_page_roles()
    assert not second
    frappe.db.commit();frappe.clear_cache()
    matrix={}
    for actor in ['Administrator','demo.manager@example.invalid','demo.tech@example.invalid','demo.dispatch@example.invalid','demo.keeper@example.invalid','demo.purchase@example.invalid','demo.accounting@example.invalid','demo.reviewer@example.invalid','demo.customer.a@example.invalid']:
        frappe.set_user(actor)
        entry={'access':workspaces.access(),'modules':[r['id'] for r in workspace_api.modules()]}
        if actor=='demo.tech@example.invalid':
            entry['counts']={dt:len(frappe.get_list(dt,fields=['name'],limit_page_length=0)) for dt in ['SHD Work Order','SHD Equipment','SHD Request','SHD Site','SHD PM Occurrence','SHD Reservation']}
            own=frappe.get_list('SHD Work Order',fields=['name'],limit_page_length=1)
            if own:
                d=tech_api.work_detail(own[0].name)
                entry['detail']={'id':d['order']['name'],'actions':d['allowed_actions'],'holds':len(d['reservations']),'uses':len(d['uses'])}
        matrix[actor]=entry
    report={'at':datetime.now(timezone.utc).isoformat(),'page_changes':changes,'second_run_changes':second,'matrix':matrix}
    Path('/home/frappe/.local/share/shd-permissions-policy-20261212/page-sync.json').write_text(json.dumps(report,indent=2))
    print(json.dumps(report))
finally:
    frappe.db.rollback();frappe.destroy()
