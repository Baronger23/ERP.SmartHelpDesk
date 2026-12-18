import os,json,frappe
os.chdir('/home/frappe/frappe-bench/sites')
frappe.init(site='shd-test.full-dev.localhost',sites_path=os.getcwd())
frappe.connect()
frappe.set_user('Administrator')
reports={}
try:
 from smart_helpdesk.tests import test_b02_queue_views,test_tech_work_sort
 for label,fn in [('m02_queue',test_b02_queue_views.run),('tech_work',test_tech_work_sort.run)]:
  try:
   frappe.set_user('Administrator')
   report=fn()
   reports[label]={"success":report.get("success"),"count":report.get("count",report.get("passed")),"checks":report["checks"],"failures":report.get("failures",[])}
  except Exception as e:
   reports[label]={"success":False,"error_type":type(e).__name__,"error":str(e)[:180]}
  finally:frappe.db.rollback()
finally:
 frappe.destroy()
print(json.dumps(reports,ensure_ascii=True))
if any(not r["success"] for r in reports.values()):raise SystemExit(1)
