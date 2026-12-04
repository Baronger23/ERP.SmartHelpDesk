import argparse,json,hashlib
from pathlib import Path
from datetime import datetime,timezone
import frappe
from frappe.utils import now_datetime,get_datetime

p=argparse.ArgumentParser();p.add_argument('--output',required=True);p.add_argument('--compare');a=p.parse_args()
frappe.init(site='shd-test.final.localhost',sites_path='.');frappe.connect()
try:
 frappe.db.sql('SET TRANSACTION READ ONLY');frappe.set_user('Administrator')
 users=['inv-purchaser-51faa76d@example.invalid','muse-tech-a-0efc9a4d@example.invalid','muse-tech-b-0efc9a4d@example.invalid','acc.manager@example.invalid','followup-reviewer-37aa86fe@example.invalid','followup-tech-37aa86fe@example.invalid','followup-reader_b-37aa86fe@example.invalid']
 knowledge=frappe.get_all('SHD Knowledge',filters={'company':'SHD Acceptance'},fields=['name','status','title','model','document_version','effective_from','effective_until','source_reference','reviewed_by','lesson_work_order','customer','site','revision','modified'],order_by='name')
 now=now_datetime()
 for k in knowledge:
  k['effective_now']='expired' if get_datetime(k.effective_until)<=now else 'future' if get_datetime(k.effective_from)>now else 'current'
 grants=frappe.get_all('SHD Access Grant',filters={'user':['in',users]},fields=['name','user','resource_type','status','company','customer','site','warehouse','actions','valid_until','revision','modified'],order_by='name')
 files=frappe.get_all('File',filters={'attached_to_name':['in',['PUR-ORD-2026-00005','PUR-ORD-2026-00008']+[k.name for k in knowledge]]},fields=['name','file_name','file_url','is_private','attached_to_doctype','attached_to_name','modified'],order_by='name')
 business={'knowledge':knowledge,'grants':grants,'files':files,'roles':{u:sorted(frappe.get_roles(u)) for u in users},'counts':{dt:frappe.db.count(dt) for dt in ['SHD Knowledge','SHD Access Grant','SHD Command','SHD Event','File']}}
 digest=hashlib.sha256(json.dumps(business,sort_keys=True,default=str).encode()).hexdigest()
 probes={}
 from smart_helpdesk.knowledge_queries import get_catalog
 for u in users:
  frappe.set_user(u)
  row={}
  for label,kwargs in [('ACC-R1-current',{'model':'ACC-R1'}),('R03-current',{'model':'QA-FOLLOWUP-37AA86FE'}),('R03-revoked',{'model':'QA-FOLLOWUP-37AA86FE','status':'Revoked','effective':'all'})]:
   try: row[label]={'status':'allowed','ids':[r['source']['name'] for r in get_catalog(**kwargs)['data']['items']]}
   except frappe.PermissionError:row[label]={'status':'denied'}
  probes[u]=row
 result={'observed_at':datetime.now(timezone.utc).isoformat(),'site':'shd-test.final.localhost','layer':'native read-only fixture inventory','knowledge':knowledge,'grants':grants,'files':files,'roles':business['roles'],'probes':probes,'business_sha256':digest,'business_counts':business['counts'],'fixture_gaps':['No dedicated fresh after-read Knowledge/WO grant revocation fixture; do not revoke existing grants.','No active future-effective record in inventoried corpus if future count is zero.','No new write intent for double click/stale write; preserve finished cases.']}
 if a.compare:result['business_unchanged']=json.loads(Path(a.compare).read_text(encoding='utf-8'))['business_sha256']==digest
 Path(a.output).write_text(json.dumps(result,indent=2,default=str),encoding='utf-8')
 print(json.dumps({'probes':probes,'knowledge_counts':{s:sum(k.effective_now==s for k in knowledge) for s in ['current','future','expired']},'files':len(files),'business_unchanged':result.get('business_unchanged')}))
finally:
 frappe.db.rollback();frappe.destroy()
