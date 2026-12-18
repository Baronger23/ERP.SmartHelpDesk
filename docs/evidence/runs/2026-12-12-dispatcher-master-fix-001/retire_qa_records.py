"""Retire only the two task-owned QA records through the existing audited command."""
import hashlib
import json
from pathlib import Path
import frappe

OUT = Path(__file__).parent
frappe.init(site='shd.localhost',sites_path='.')
frappe.connect()
try:
    from smart_helpdesk.api import execute
    frappe.set_user('Administrator')
    equipment = frappe.get_doc('SHD Equipment','t2u5r5ntfk')
    plan = frappe.get_doc('SHD PM Plan','tjos8vrpjp')
    assert equipment.equipment_code=='QA-M04-FIX-MXKE92T9'
    assert equipment.owner==plan.owner=='demo.ops.dispatch.1@example.invalid'
    assert plan.equipment==equipment.name
    assert equipment.status=='Active' and plan.status=='Draft'
    assert frappe.db.count('SHD Request',{'equipment':equipment.name})==0
    assert frappe.db.count('SHD Incident',{'equipment':equipment.name})==0
    assert frappe.db.count('SHD PM Plan',{'equipment':equipment.name})==1
    assert frappe.db.count('SHD PM Occurrence',{'plan':plan.name})==0
    for doc in [equipment,plan]:
        field = doc.meta.get_field('status')
        assert field.fieldtype=='Data' or 'Revoked' in (field.options or '').splitlines()
    def protected():
        result = {}
        for table in ['__Auth','tabHas Role','tabBin','tabStock Entry','tabStock Ledger Entry','tabGL Entry','tabSales Invoice','tabPayment Entry']:
            rows = frappe.db.sql('SELECT * FROM `' + table + '`',as_dict=True)
            text = '\n'.join(sorted(json.dumps(dict(r),sort_keys=True,default=str) for r in rows))
            result[table] = {'count':len(rows),'sha256':hashlib.sha256(text.encode()).hexdigest()}
        return result
    before = protected()
    reason = 'Retire task-owned QA form regression records: port 8000 served the main site despite the test hostname. Keep audit history; do not use these fixtures for operations.'
    retired = []
    for doc in [plan,equipment]:
        retired.append(execute('revoke',{'record_type':doc.doctype,'name':doc.name,'reason':reason},'m04-fix-retire-'+doc.name))
    after = protected()
    assert before==after, 'Protected stock/accounting/auth/roles changed during retirement'
    frappe.db.commit()
    report = {'site':frappe.local.site,'actor':'Administrator','method':'Existing api.execute revoke command',
              'records':retired,'status':'REVOKED_WITH_AUDIT_RETAINED','before':before,'after':after,
              'protected_tables_unchanged':before==after,'deleted_records':0,'role_changes':False}
    (OUT/'qa-retirement.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({k:v for k,v in report.items() if k not in ['before','after']}))
finally:
    frappe.db.rollback()
    frappe.destroy()
