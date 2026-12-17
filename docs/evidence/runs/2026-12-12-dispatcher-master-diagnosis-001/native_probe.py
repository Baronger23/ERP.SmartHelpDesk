"""Read-only diagnosis of the Dispatcher master-form Company lookup."""
import json
from datetime import datetime, timezone
from pathlib import Path
import frappe

frappe.init(site='shd.localhost', sites_path='.')
frappe.connect()
try:
    user = 'demo.ops.dispatch.1@example.invalid'
    frappe.set_user(user)
    from smart_helpdesk.api import master_catalog
    from frappe.desk.search import search_link
    catalog = master_catalog()
    permissions = {doctype:{ptype:bool(frappe.has_permission(doctype,ptype)) for ptype in ['read','select','create']}
                   for doctype in ['Company','Customer','SHD Site','SHD Equipment','SHD PM Plan']}
    try:
        search_link(doctype='Company',txt='',reference_doctype='',page_length=10,link_fieldname='company')
        lookup = {'denied':False}
    except frappe.PermissionError:
        frappe.clear_messages()
        lookup = {'denied':True,'exception':'PermissionError'}
    sites = frappe.get_list('SHD Site',fields=['name','company','customer'],limit_page_length=1)
    report = {'observed_at':datetime.now(timezone.utc).isoformat(),'site':frappe.local.site,'actor':user,
              'roles':frappe.get_roles(),'permissions':permissions,'Company_search_link':lookup,
              'catalog_allows_equipment':'SHD Equipment' in catalog,'catalog_allows_PM_plan':'SHD PM Plan' in catalog,
              'scope_fields':{doctype:[{k:f.get(k) for k in ['fieldname','fieldtype','options']} for f in catalog[doctype][:3]]
                              for doctype in ['SHD Equipment','SHD PM Plan']},
              'readable_site_exists':bool(sites),'readable_site_has_company_customer':bool(sites and sites[0].company and sites[0].customer),
              'business_writes':False,'role_changes':False}
    Path(__file__).with_name('native.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report))
finally:
    frappe.db.rollback()
    frappe.destroy()
