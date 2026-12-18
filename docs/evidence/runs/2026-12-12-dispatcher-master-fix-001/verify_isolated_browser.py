"""Verify final browser writes in the explicitly bound synthetic site."""
import hashlib
import json
from pathlib import Path
import frappe

OUT = Path(__file__).parent
frappe.init(site='shd-test.details-regression-1212.localhost',sites_path='.')
frappe.connect()
try:
    frappe.set_user('Administrator')
    baseline = json.loads((OUT/'native.json').read_text())
    equipment = frappe.get_doc('SHD Equipment','16ru21qjgb')
    plan = frappe.get_doc('SHD PM Plan','1p15i89pe4')
    actor = baseline['actor']
    commands = frappe.get_all('SHD Command',filters={'actor':actor,'command_type':'register','status':'Applied'},fields=['name','result'])
    commands = [c for c in commands if frappe.parse_json(c.result).get('name') in [equipment.name,plan.name]]
    events = frappe.get_all('SHD Event',filters={'aggregate_id':['in',[equipment.name,plan.name]]},fields=['name','actor','event_type'])
    exclude = {'tabSHD Equipment':{equipment.name},'tabSHD PM Plan':{plan.name},
               'tabSHD Command':{c.name for c in commands},'tabSHD Event':{e.name for e in events}}
    comparisons = {}
    for table, expected in baseline['before'].items():
        rows = frappe.db.sql('SELECT * FROM `' + table + '`',as_dict=True)
        rows = [r for r in rows if r.get('name') not in exclude.get(table,set())]
        body = '\n'.join(sorted(json.dumps(dict(r),sort_keys=True,default=str) for r in rows))
        comparisons[table] = len(rows)==expected['count'] and hashlib.sha256(body.encode()).hexdigest()==expected['sha256']
    checks = {'actual-site-confirmed':frappe.local.site=='shd-test.details-regression-1212.localhost',
              'equipment-active':equipment.status=='Active','PM-draft':plan.status=='Draft',
              'PM-source-equipment':plan.equipment==equipment.name,
              'same-scope':all(equipment.get(k)==plan.get(k) for k in ['company','customer','site']),
              'correct-actor':equipment.owner==plan.owner==actor,
              'one-receipt-per-create':len(commands)==2,
              'one-event-per-create':len(events)==2 and all(e.actor==actor and e.event_type=='Created' for e in events),
              'PM-zero-threshold':frappe.parse_json(plan.checklist)[0]['min']==0,
              'all-existing-rows-unchanged':all(comparisons.values())}
    report = {'site':frappe.local.site,'web_port':8014,'checks':checks,'success':all(checks.values()),
              'new_records':{'equipment':equipment.name,'plan':plan.name,'commands':[c.name for c in commands],
                             'events':[e.name for e in events]},'existing_rows':comparisons,
              'table_count':len(comparisons),'business_writes':False}
    (OUT/'isolated-browser-native.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({k:v for k,v in report.items() if k!='existing_rows'}))
finally:
    frappe.db.rollback()
    frappe.destroy()
