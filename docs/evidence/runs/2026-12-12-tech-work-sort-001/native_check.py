"""Execute the read-only regression against the existing synthetic fixture."""
import json
from pathlib import Path
import frappe

frappe.init(site='shd-test.details-regression-1212.localhost',sites_path='.')
frappe.connect()
try:
    from smart_helpdesk.tests.test_tech_work_sort import run
    report = run()
    report['site'] = frappe.local.site
    Path(__file__).with_name('native.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({k:v for k,v in report.items() if k not in ['checks','before','after']}))
finally:
    frappe.db.rollback()
    frappe.destroy()
