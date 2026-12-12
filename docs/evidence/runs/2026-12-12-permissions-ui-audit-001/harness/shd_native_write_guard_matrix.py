from pathlib import Path
import json,os
os.chdir('/home/frappe/frappe-bench/sites')
import frappe
frappe.init(site='shd-test.full-dev.localhost',sites_path='.')
frappe.connect()
from smart_helpdesk.schema import SCHEMAS
root=Path('/home/frappe/.local/share/shd-permissions-ui-audit-20261212')
cases=[]
try:
    actors=[a['user'] for a in json.loads((root/'actors-and-commands.json').read_text())['actors'] if a['user']!='Administrator']
    for actor in actors:
        frappe.set_user(actor)
        for dt in SCHEMAS:
            for operation in ['create','write','delete','submit','cancel','export','print']:
                allowed=bool(frappe.has_permission(dt,operation))
                cases.append({'actor':actor,'doctype':dt,'operation':operation,'expected':False,'actual':allowed,'status':'FAIL' if allowed else 'PASS'})
    report={'total':len(cases),'failures':[c for c in cases if c['status']=='FAIL'],'cases':cases}
    report['success']=not report['failures']
    (root/'native-write-guard-matrix.json').write_text(json.dumps(report,indent=2))
    print(json.dumps({'total':report['total'],'success':report['success'],'failures':report['failures'][:10]}))
finally:
    frappe.db.rollback()
    frappe.destroy()
