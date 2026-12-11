"""Real P5 registration/review HTTP tests on dedicated owned synthetic applicants."""
import argparse,json,secrets,sys,uuid
from pathlib import Path
from platform_client import PlatformClient
from workspace_common import Evidence
p=argparse.ArgumentParser();p.add_argument('--runtime',required=True);p.add_argument('--evidence',required=True,type=Path);a=p.parse_args()
c=PlatformClient(a.runtime);path=c.root/'operator/p5-fixtures.json';state=json.loads(path.read_text())
if state.get('owner')!='P5-enterprise-onboarding':raise RuntimeError('P5 ownership required')
e=Evidence(a.evidence,['P5-T1','P5-T2'],'http',{'runtime':str(c.root)});error=None

def save():
 from localio import atomic_json
 atomic_json(path,state)
def request(session,payload,key=None):return c.rpc(session,'request_tenant',{'payload':payload,'idempotency_key':key or str(uuid.uuid4())},True)
def operation(session,t,kind,reason='P5 synthetic application review',key=None,version=None):return c.rpc(session,'request_operation',{'payload':{'tenant_id':t['tenant_id'],'kind':kind,'reason':reason,'expected_version':t['version'] if version is None else version},'idempotency_key':key or str(uuid.uuid4())},True)
try:
 sys.path.insert(0,str(Path(__file__).resolve().parents[3]/'infra/provisioning-executor'))
 owner=c.session(state['accounts']['alpha']['email'],password=state['accounts']['alpha']['password']);other=c.session(state['accounts']['outsider']['email'],password=state['accounts']['outsider']['password']);admin=c.session('admin')
 base={'slug':'p5-review-'+secrets.token_hex(3),'display_name':'P5 Review Synthetic','region':'local','profile':'vn-vnd-1','activation_policy':'Approval','admin_email':state['accounts']['alpha']['email'],'contact_name':'P5 Synthetic Applicant','contact_phone':'+84 900 000 005','requirements':'Synthetic industrial maintenance onboarding'}
 previous=state.get('reviews',[])[-1] if state.get('reviews') else None
 if previous and c.tenant(admin,previous['tenant_id'])['onboarding']['status']=='Requested':base=previous['payload']
 else:previous=None
 for label,patch in [('reserved',{'slug':'platform'}),('invalid-slug',{'slug':'Bad.Slug'}),('invalid-company',{'display_name':' '}),('spoof-email',{'admin_email':'foreign@p5.example.invalid'}),('missing-contact',{'contact_name':''}),('long-phone',{'contact_phone':'1'*41}),('long-needs',{'requirements':'x'*2001}),('invalid-policy',{'activation_policy':[]}),('unknown-plan',{'plan':'Enterprise'}),('unsupported-profile',{'profile':'other'})]:
  status,_,err=request(owner,{**base,**patch});e.check(label,status==400,'Backend rejects invalid application before creating tenant',{'http':status,'code':err and err['code']})
 key=previous['key'] if previous else str(uuid.uuid4());status,data,err=request(owner,base,key);e.check('request',status==201 and data['tenant']['onboarding']['status']=='Requested','Valid real request is pending review',{'http':status,'tenant_id':data and data['tenant_id']});t=data['tenant']
 if not previous:state.setdefault('reviews',[]).append({'tenant_id':t['tenant_id'],'slug':t['slug'],'key':key,'payload':base});save()
 status,replay,_=request(owner,base,key);e.check('duplicate-request',status==201 and replay['tenant_id']==t['tenant_id'],'Identical key/payload replays one tenant',{'http':status,'tenant_id':replay and replay['tenant_id']})
 status,_,err=request(owner,{**base,'requirements':'Different body'},key);e.check('request-hash-conflict',status==409 and err['code']=='IDEMPOTENCY_CONFLICT','Changed intent cannot reuse key',{'http':status,'code':err and err['code']})
 status,_,err=request(other,{**base,'admin_email':state['accounts']['outsider']['email']});e.check('slug-collision',status==409 and err['code']=='SLUG_UNAVAILABLE','Same slug cannot create a second tenant',{'http':status,'code':err and err['code']})
 for kind in ('confirm','reject','activate'):
  status,_,err=operation(owner,t,kind);e.check('unauthorized-'+kind,status==403,'Applicant cannot decide access directly',{'http':status,'code':err and err['code']})
 for method in ('get_tenant','get_history'):
  status,_,err=c.rpc(other,method,{'tenant_id':t['tenant_id']});e.check('other-owner-'+method,status==404,'Owner membership rechecked before projection/history',{'http':status,'code':err and err['code']})
 status,_,err=operation(admin,t,'reject',reason='');e.check('reject-needs-reason',status==400,'Empty rejection reason fails validation',{'http':status,'code':err and err['code']})
 key=str(uuid.uuid4());status,result,err=operation(admin,t,'reject',reason='Synthetic missing deployment requirements',key=key);e.check('admin-reject',status==200 and result['operation_id'] is None and result['tenant']['onboarding']['status']=='Rejected','Review rejection records reason without provisioning job',{'http':status,'operation_id':result and result['operation_id']})
 status,replay,_=operation(admin,t,'reject',reason='Synthetic missing deployment requirements',key=key);e.check('reject-replay',status==200 and replay['tenant_id']==t['tenant_id'],'Duplicate rejection converges',{'http':status})
 rejected=c.tenant(admin,t['tenant_id']);e.check('rejected-state-separate',rejected['lifecycle']=='Requested' and rejected['provisioning_state']=='Pending' and rejected['operation_id'] is None and rejected['actions']==[],'Review status separate from lifecycle; no bind/job action after rejection',{'review':rejected['onboarding']['status'],'lifecycle':rejected['lifecycle'],'provisioning':rejected['provisioning_state'],'actions':rejected['actions']})
 status,_,err=operation(admin,rejected,'confirm');e.check('rejected-cannot-approve',status==409,'Rejected application has no confirm transition',{'http':status,'code':err and err['code']})
 status,listing,_=c.rpc(admin,'list_tenants',{'search':t['slug'],'review_status':'Rejected','limit':1});e.check('backend-search-review-filter',status==200 and len(listing['items'])==1 and listing['items'][0]['tenant_id']==t['tenant_id'],'Bounded backend search and review filter select real request',{'http':status,'items':len(listing['items']) if listing else None})
 status,hist,_=c.rpc(owner,'get_history',{'tenant_id':t['tenant_id'],'limit':1});e.check('owner-audit-history',status==200 and bool(hist['items']) and hist['items'][0]['action']=='reject','Owner sees authorized review audit, no raw payload/details',{'http':status,'action':hist['items'][0]['action'] if hist else None})
 token=hist['next_cursor'];e.check('history-pagination',bool(token),'Review has multiple real audit events',{'next_cursor':bool(token)})
 status,page,_=c.rpc(owner,'get_history',{'tenant_id':t['tenant_id'],'limit':1,'cursor':token});e.check('history-next-page',status==200 and page['items'][0]['name']!=hist['items'][0]['name'],'Signed history cursor advances real records',{'http':status})
 status,_,err=c.rpc(admin,'get_history',{'tenant_id':t['tenant_id'],'limit':1,'cursor':token});e.check('history-actor-binding',status==400 and err['code']=='INVALID_CURSOR','Owner cursor unusable by different actor',{'http':status,'code':err and err['code']})
 status,page,_=c.rpc(admin,'list_tenants',{'limit':1});e.check('list-cursor-present',status==200 and bool(page['next_cursor']),'Existing platform tenants provide real bounded pagination',{'http':status,'next_cursor':bool(page and page['next_cursor'])})
 status,_,err=c.rpc(admin,'list_tenants',{'limit':1,'cursor':page['next_cursor'],'review_status':'Rejected'});e.check('list-filter-binding',status==400 and err['code']=='INVALID_CURSOR','Cursor cannot be reused with different filter',{'http':status,'code':err and err['code']})
 for name,params in [('bad-review',{'review_status':'Paid'}),('bad-lifecycle',{'lifecycle':'Injected'}),('long-search',{'search':'x'*101})]:
  status,_,err=c.rpc(admin,'list_tenants',params);e.check(name,status==400,'Invalid backend filter is rejected',{'http':status,'code':err and err['code']})
except Exception as ex:
 error=ex
 (c.root/'operator/p5-http-failure-private.txt').write_text(__import__('traceback').format_exc())
finally:e.finish('onboarding_http.py',error,['Real HTTP against P5-only applicant identities. Does not yet prove provisioning, native ERP or browser acceptance.']);c.close()
raise SystemExit(int(error is not None))
