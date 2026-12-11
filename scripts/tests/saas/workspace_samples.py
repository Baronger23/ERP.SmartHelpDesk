"""Capture sanitized native read DTOs for P4 contract validation."""
import argparse,json
from pathlib import Path
from datetime import datetime,timedelta
from workspace_common import WorkspaceClient,Evidence
p=argparse.ArgumentParser();p.add_argument('--runtime',required=True);p.add_argument('--evidence',required=True,type=Path);a=p.parse_args()
c=WorkspaceClient(a.runtime);state=c.fixtures();e=Evidence(a.evidence,['P4-contracts'],'native-http',{'runtime':str(c.root)});err=None
try:
 for t in state['tenants']:
  s=c.tenant_session(t,'manager');scope=t['scopes'][0];at=s.get(t['url']+'/api/method/smart_helpdesk.staff_workspace.bootstrap').json()['message']['observed_at'];day=at[:10]
  work=c.operator('inspect',{'tenant':t['key'],'doctype':'SHD Work Order','fields':['name'],'filters':{'site':scope['site']}})[-1]['name']
  if t['key']=='alpha': work='t4nbbsj8oa'
  for method,payload in [('dispatch',{'start_date':day,'end_date':day}),('candidates',{'work_order_id':work,'starts_at':day+'T22:00','ends_at':day+'T22:30'}),('execution',{'work_order_id':work}),('readiness',{'work_order_id':work,'needed_at':at}),('supply',{'work_order_id':work}),('finance',{'work_order_id':work}),('knowledge',{}),('notifications',{}),('kpi',{'company':t['company'],'period_start':day+'T00:00','period_end':str(datetime.fromisoformat(day)+timedelta(days=1))})]:
   endpoint={'dispatch':'service_queries.get_dispatch_schedule','candidates':'service_queries.check_dispatch_candidates','execution':'staff_workspace.execution','readiness':'supply_queries.get_material_readiness_v2','supply':'supply_queries.get_supply_status','finance':'finance_queries.get_work_order_finance','knowledge':'knowledge_queries.get_catalog','notifications':'service_queries.get_user_notifications','kpi':'service_queries.get_kpi_dashboard'}[method]
   r=s.post(t['url']+'/api/method/smart_helpdesk.'+endpoint,json=payload,timeout=45);raw=r.json();d=raw.get('message');x=raw.get('exc_type');e.check(t['key']+'-'+method,r.status_code==200,'Real contract read succeeds',{'http':r.status_code,'error':x})
   (e.root/(t['key']+'-'+method+'.json')).write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n')
except Exception as ex:err=ex
finally:e.finish('workspace_samples.py',err)
raise SystemExit(int(err is not None))
