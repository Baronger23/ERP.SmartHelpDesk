import json
from pathlib import Path
from datetime import datetime, timezone
import frappe
path=Path('/mnt/d/PROJECT/ERP.SmartHelpDesk/docs/evidence/runs/2026-12-02-browser-followups-prep-001')
inputs=json.loads((path/'scenario-inputs.json').read_text())
frappe.init(site=inputs['site'],sites_path='.')
frappe.connect()
frappe.set_user('Administrator')
try:
    user=frappe.get_doc('User',inputs['users']['author'])
    user.remove_roles('AIS Field Technician')
    user.add_roles('Sales User')
    from smart_helpdesk.api import execute
    execute('register',{'record_type':'SHD Access Grant','values':{**inputs['scopes']['A'],'user':inputs['users']['tech'],'resource_type':'Knowledge','actions':'read,operate','valid_until':inputs['future']}},'followup-knowledge-reader-'+inputs['key'])
    inputs['original_reader_a']=inputs['users']['reader_a']
    inputs['users']['reader_a']=inputs['users']['tech']
    inputs['roles']['author']=['AIS Knowledge Reviewer','Sales User']
    inputs['roles']['reader_a']=frappe.get_roles(inputs['users']['tech'])
    adjustment={'at':datetime.now(timezone.utc).isoformat(),'author_roles':frappe.get_roles(user.name),'reader_a':inputs['users']['reader_a'],'reason':'Author is knowledge reviewer rather than an unassigned field technician; reader A is the technician actually assigned to accepted source. Only synthetic fixture identities changed.'}
    (path/'fixture-adjustment.json').write_text(json.dumps(adjustment,indent=2))
    (path/'scenario-inputs-adjusted.json').write_text(json.dumps(inputs,indent=2))
    frappe.db.commit()
    print('Synthetic fixture roles corrected; business guards unchanged')
finally:
    frappe.destroy()
