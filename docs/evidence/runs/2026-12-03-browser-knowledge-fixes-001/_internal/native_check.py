"""Use existing fixture rows in a read-only transaction; never create a test case."""
from pathlib import Path
from datetime import datetime,timezone
import json,sys
import frappe
from smart_helpdesk.security import permits
from smart_helpdesk.knowledge_queries import get_catalog

path=Path(sys.argv[1])
if path.exists():raise RuntimeError("New output required")
frappe.init(site="shd-test.final.localhost",sites_path=".");frappe.connect()
try:
 frappe.db.sql("SET TRANSACTION READ ONLY")
 cases=[];details={}
 def check(name,ok,actual):
  cases.append({"id":name,"status":"PASS" if ok else "FAIL","actual":actual})
 tech="muse-tech-a-0efc9a4d@example.invalid"
 frappe.set_user(tech)
 expected={"2cnbrn56r9":True,"2cn8mdnim9":False,"2co1t6v5rr":False,"2cospcpkus":False,"2co3vmtjjs":False,"2cpsi06no0":False}
 for name,allowed in expected.items():
  doc=frappe.get_doc("SHD Knowledge",name)
  got=doc.has_permission("read")
  check("native-read-"+name,got==allowed,got)
 visible=frappe.get_list("SHD Knowledge",fields=["name","status"],limit_page_length=100)
 names=[x.name for x in visible]
 check("native-list-publication",set(names)=={"2cnbrn56r9","2cov47dp8u"},names)
 items=get_catalog(model="ACC-R1")["data"]["items"]
 check("catalog-API-current-scope",[x["source"]["name"] for x in items]==["2cnbrn56r9"],[x["source"]["name"] for x in items])
 file=frappe.get_doc("File","b92925ba35")
 check("expired-source-private-file-denied",not file.has_permission("read"),file.has_permission("read"))
 try:
  get_catalog(model="ACC-R1",status="Draft")
  check("consumer-history-filter-denied",False,"allowed")
 except frappe.PermissionError:
  check("consumer-history-filter-denied",True,"denied")
 frappe.set_user("acc.manager@example.invalid")
 for name in ("2cn8mdnim9","2co1t6v5rr","ll6jg3ot85"):
  doc=frappe.get_doc("SHD Knowledge",name)
  check("reviewer-history-"+name,doc.has_permission("read"),doc.has_permission("read"))
  check("reviewer-operate-preserved-"+name,permits(doc,"operate"),permits(doc,"operate"))
 frappe.set_user("followup-reviewer-37aa86fe@example.invalid")
 doc=frappe.get_doc("SHD Knowledge","2cn8mdnim9")
 check("reviewer-wrong-site-still-denied",not doc.has_permission("read"),doc.has_permission("read"))
 own=frappe.get_doc("SHD Knowledge","ll6jg3ot85")
 check("reviewer-own-lesson-history",own.has_permission("read"),own.has_permission("read"))
 details["tech_roles"]=frappe.get_roles(tech)
 result={"observed_at":datetime.now(timezone.utc).isoformat(),"layer":"native read-only","site":"shd-test.final.localhost",
  "checks":cases,"details":details,"overall_status":"PASS" if all(c["status"]=="PASS" for c in cases) else "FAIL",
  "limitations":["Existing fixture only; no insert/update/submit/revoke or replay. Scope is publication access, not all MC15-MC18."]}
 path.write_text(json.dumps(result,indent=2),encoding="utf-8")
 print(json.dumps({"status":result["overall_status"],"checks":len(cases),"failed":[c for c in cases if c["status"]=="FAIL"]}))
finally:
 frappe.db.rollback();frappe.destroy()
