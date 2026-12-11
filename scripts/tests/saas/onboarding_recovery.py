"""Real P5 concurrent approval, transient retry and worker crash/restart recovery."""
import argparse,hashlib,json,os,secrets,subprocess,sys,time,uuid
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from platform_client import PlatformClient
from workspace_common import Evidence
ROOT=Path(__file__).resolve().parents[3];sys.path.insert(0,str(ROOT/'infra/provisioning-executor'))
from localio import atomic_json
p=argparse.ArgumentParser();p.add_argument('--runtime',required=True);p.add_argument('--evidence',type=Path,required=True);a=p.parse_args();c=PlatformClient(a.runtime)
path=c.root/'operator/p5-fixtures.json';state=json.loads(path.read_text())
if os.geteuid()!=0 or state.get('owner')!='P5-enterprise-onboarding':raise RuntimeError('Owned synthetic P5 root required')
e=Evidence(a.evidence,['P5-T2','P5-T3'],'native/http/concurrency',{'runtime':str(c.root)});error=None;faulted=False;timeline=[]

def native(action,payload):
 r=subprocess.run([sys.executable,str(ROOT/'scripts/tests/saas/platform_test_control.py'),action,'--runtime',str(c.root)],input=json.dumps(payload).encode(),capture_output=True,timeout=70)
 if r.returncode:
  (c.root/'operator/p5-recovery-native-private.txt').write_bytes(r.stdout+r.stderr);raise RuntimeError('NATIVE_TEST_CONTROL_FAILED:'+action)
 return json.loads(r.stdout) if r.stdout.strip() else None

def start():
 r=subprocess.run(['/usr/bin/python3',str(ROOT/'infra/deploy/platform_local.py'),'start','--run-id',c.marker['run_id'],'--runtime',str(c.root)],capture_output=True,timeout=70)
 if r.returncode:raise RuntimeError('OWNED_START_FAILED')

def wait_active(admin,t):
 deadline=time.monotonic()+900;last=None
 while time.monotonic()<deadline:
  item=c.tenant(admin,t['tenant_id']);status,op,_=c.rpc(admin,'get_operation',{'operation_id':item['operation_id']});current=[item['lifecycle'],op['kind'],op['status'],op['step'],op['attempts'],op['error_code']]
  if current!=last:print(json.dumps(current),flush=True);timeline.append(current);last=current
  if item['lifecycle']=='Active':return item,op
  if op['status'] in ('Failed','ManualReview'):raise RuntimeError('RECOVERY_OPERATION_FAILED:'+str(op['error_code']))
  time.sleep(2)
 raise RuntimeError('ACTIVE_TIMEOUT')
try:
 admin=c.session('admin');alpha=state['tenants'][0];current=c.tenant(admin,alpha['tenant_id'])
 e.check('alpha-active-before-fault',current['lifecycle']=='Active','Fault drills wait until browser Alpha provisioning completes',{'tenant_id':alpha['tenant_id'],'lifecycle':current['lifecycle']})
 faults=c.root/'broker/faults.json'
 if faults.exists() and any(json.loads(faults.read_text()).values()):raise RuntimeError('EXISTING_FAULT_CONFIGURATION')
 account=state['accounts']['beta'];owner=c.session(account['email'],password=account['password'])
 existing=next((x for x in state['tenants'] if x['key']=='beta'),None)
 if existing:raise RuntimeError('BETA_ALREADY_CREATED_USE_REVIEWED_RESUME')
 payload={'slug':'p5-beta-'+secrets.token_hex(3),'display_name':'P5 Tây Hải Synthetic','region':'local','profile':'vn-vnd-1','activation_policy':'Approval','admin_email':account['email'],'contact_name':'P5 Beta Synthetic','contact_phone':'+84 900 000 006','requirements':'Synthetic independent business, recovery and isolation'}
 status,result,err=c.rpc(owner,'request_tenant',{'payload':payload,'idempotency_key':str(uuid.uuid4())},True)
 e.check('beta-register',status==201,'Independent Beta owner requests an actual tenant',{'http':status,'tenant_id':result and result['tenant_id']})
 t=result['tenant'];entry={'key':'beta','tenant_id':t['tenant_id'],'slug':t['slug'],'company':t['display_name'],'site_key':t['slug']+'.'+c.marker['domain_suffix'],'url':'https://'+t['slug']+'.'+c.marker['domain_suffix']+':8445','new_owner_password':secrets.token_urlsafe(32)};state['tenants'].append(entry);atomic_json(path,state)
 native('fault',{'fail_before':'allocate','crash_worker_after':'bootstrap'});faulted=True
 sessions=[c.session('admin'),c.session('admin')];intents=[{'payload':{'tenant_id':t['tenant_id'],'kind':'confirm','expected_version':t['version'],'reason':'P5 concurrent approval recovery synthetic'},'idempotency_key':str(uuid.uuid4())} for _ in sessions]
 def approve(pair):return c.rpc(pair[0],'request_operation',pair[1],True)
 with ThreadPoolExecutor(max_workers=2) as pool:responses=list(pool.map(approve,zip(sessions,intents)))
 e.check('concurrent-approval',sorted(x[0] for x in responses)==[202,409],'Two real MariaDB HTTP approvals serialize to one winner',{'statuses':[x[0] for x in responses],'codes':[x[2] and x[2]['code'] for x in responses]})
 winner=next(i for i,x in enumerate(responses) if x[0]==202);opid=responses[winner][1]['operation_id']
 status,replay,err=c.rpc(sessions[winner],'request_operation',intents[winner],True);e.check('duplicate-approval',status==202 and replay['operation_id']==opid,'Same approval key returns original operation despite changed version',{'http':status,'operation_id':replay and replay['operation_id']})
 deadline=time.monotonic()+900;last=None
 while time.monotonic()<deadline:
  status,op,_=c.rpc(admin,'get_operation',{'operation_id':opid});worker=int((c.root/'provisioning-worker.pid').read_text());alive=(Path('/proc')/str(worker)/'cwd').exists();now=[op['status'],op['step'],op['attempts'],op['error_code'],alive]
  if now!=last:print(json.dumps(now),flush=True);timeline.append(now);last=now
  if not alive:break
  if op['status'] in ('Failed','ManualReview'):raise RuntimeError('CRASH_FIXTURE_FAILED:'+str(op['error_code']))
  time.sleep(2)
 else:raise RuntimeError('WORKER_CRASH_TIMEOUT')
 e.check('actual-worker-crash',op['status']=='Running' and op['step']=='bootstrap' and 'bootstrap' not in op['completed_steps'] and op['attempts']>=2,'Worker exit97 occurs after real bootstrap effect, before DB acknowledgement; initial transient retry also observed',{'operation_id':opid,'status':op['status'],'step':op['step'],'attempts':op['attempts'],'completed_steps':op['completed_steps'],'worker_alive':alive})
 records=[json.loads(p.read_text()) for p in (c.root/'broker/resources').glob('*.json') if '-result' not in p.name];resources=[x for x in records if x.get('tenant_id')==t['tenant_id'] and 'checkpoints' in x]
 e.check('one-bootstrap-effect',len(resources)==1 and 'bootstrap' in resources[0]['checkpoints'],'Exactly one owned resource has completed bootstrap postcondition',{'resource_count':len(resources),'bootstrap_checkpoint':bool(resources and 'bootstrap' in resources[0]['checkpoints'])})
 invitation=c.root/'broker/secrets'/(resources[0]['binding_id']+'-account-setup.json');before=hashlib.sha256(invitation.read_bytes()).hexdigest()
 native('lease',{'operation_id':opid});start();active,final=wait_active(admin,t)
 e.check('automatic-recovery-active',active['valid_until'] is None and final['kind']=='activate' and final['status']=='Succeeded','Restarted worker recovers same provision, reuses bootstrap and automatically activates',{'tenant_id':active['tenant_id'],'lifecycle':active['lifecycle'],'valid_until':active['valid_until'],'activation_operation':final['operation_id']})
 e.check('invitation-idempotent',hashlib.sha256(invitation.read_bytes()).hexdigest()==before,'Replayed bootstrap preserves native invitation token/delivery rather than rotating it',{'private_outbox_unchanged':True})
except Exception as ex:
 error=ex;(c.root/'operator/p5-recovery-failure-private.txt').write_text(__import__('traceback').format_exc())
finally:
 if faulted:
  try:native('fault',{});start()
  except Exception as restore:error=restore
 (e.root/'timeline.json').write_text(json.dumps(timeline,indent=2)+'\n');e.finish('onboarding_recovery.py',error,['Owned Beta only; synthetic fault protocol and explicit lease expiry do not alter system clock. Existing legacy/P3/P4 resources are not reset.']);c.close()
raise SystemExit(int(error is not None))
