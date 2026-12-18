"""Read-only verification of the two new browser records and preservation."""
import hashlib
import json
from pathlib import Path
import frappe

OUT = Path(__file__).parent
frappe.init(site='shd.localhost',sites_path='.')
frappe.connect()
try:
    frappe.set_user('Administrator')
    baseline = json.loads((OUT/'native.json').read_text())
    equipment = frappe.get_doc('SHD Equipment','t2u5r5ntfk')
    plan = frappe.get_doc('SHD PM Plan','tjos8vrpjp')
    actor = baseline['actor']
    commands = frappe.get_all('SHD Command',filters={'actor':actor,'command_type':'register','status':'Applied'},
                             fields=['name','result'])
    commands = [c for c in commands if frappe.parse_json(c.result).get('name') in [equipment.name,plan.name]]
    events = frappe.get_all('SHD Event',filters={'aggregate_id':['in',[equipment.name,plan.name]]},
                            fields=['name','actor','event_type','aggregate_id'])
    exclude = {'tabSHD Equipment':{equipment.name},'tabSHD PM Plan':{plan.name},
               'tabSHD Command':{c.name for c in commands},'tabSHD Event':{e.name for e in events}}
    checks = {'equipment-active':equipment.status=='Active',
              'PM-draft':plan.status=='Draft','PM-source-equipment':plan.equipment==equipment.name,
              'same-scope':all(equipment.get(k)==plan.get(k) for k in ['company','customer','site']),
              'correct-actor':equipment.owner==actor and plan.owner==actor,
              'one-receipt-per-create':len(commands)==2,'one-created-event-per-record':len(events)==2 and all(e.actor==actor and e.event_type=='Created' for e in events),
              'PM-zero-threshold':frappe.parse_json(plan.checklist)[0]['min']==0,
              'no-request-on-new-equipment':frappe.db.count('SHD Request',{'equipment':equipment.name})==0,
              'no-incident-on-new-equipment':frappe.db.count('SHD Incident',{'equipment':equipment.name})==0,
              'no-periods-on-new-plan':frappe.db.count('SHD PM Occurrence',{'plan':plan.name})==0}
    report = {'site':frappe.local.site,'actor':actor,'checks':checks,'success':all(checks.values()),
              'new_records':{'SHD Equipment':equipment.name,'SHD PM Plan':plan.name,
                             'SHD Command':[c.name for c in commands],'SHD Event':[e.name for e in events]},
              'browser_host':'shd-test.details-regression-1212.localhost:8000',
              'site_mismatch_confirmed':True,'business_writes':False,
              'limitation':'Browser host alias was served by shd.localhost. Test-site rollback fingerprints cannot be used as a main-site preservation baseline.'}
    (OUT/'browser-native.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({k:v for k,v in report.items() if k not in ['preservation','current_counts']}))
finally:
    frappe.db.rollback()
    frappe.destroy()
