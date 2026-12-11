"""P5 real realm/isolation and suspend/session/RQ/scheduler admission checks."""
import argparse,hashlib,json,secrets,subprocess,sys,time
from pathlib import Path
from urllib.parse import urlparse
import requests
from platform_client import PlatformClient
from workspace_common import Evidence
ROOT=Path(__file__).resolve().parents[3]
p=argparse.ArgumentParser();p.add_argument('--runtime',required=True);p.add_argument('--evidence',type=Path,required=True);a=p.parse_args();c=PlatformClient(a.runtime);state=json.loads((c.root/'operator/p5-fixtures.json').read_text())
if state.get('owner')!='P5-enterprise-onboarding':raise RuntimeError('P5 ownership required')
tenants={t['key']:t for t in state['tenants']};e=Evidence(a.evidence,['P5-T5','P1-P4-regression'],'http/native-rq/scheduler',{'runtime':str(c.root)});error=None;admin=None;paused=False

def native(action,payload=None):
 r=subprocess.run([sys.executable,str(ROOT/'scripts/tests/saas/platform_test_control.py'),action,'--runtime',str(c.root)],input=json.dumps(payload or {}).encode(),capture_output=True,timeout=70)
 if r.returncode:
  (c.root/'operator/p5-admission-native-private.txt').write_bytes(r.stdout+r.stderr);raise RuntimeError('NATIVE_CONTROL_FAILED:'+action)
 return json.loads(r.stdout) if r.stdout.strip() else None

def login(t,who):
 account=state['accounts'][t['key']] if who=='owner' else t['accounts'][who];password=t['new_owner_password'] if who=='owner' else account['password']
 return c.session(account['email'],base=t['url'],password=password)

def boot(s,t):
 r=s.get(t['url']+'/api/method/smart_helpdesk.staff_workspace.bootstrap',timeout=30);d=r.json().get('message',{}).get('data',{});return r,d

def transition(kind):
 status,result,err=c.action(admin,tenants['alpha']['tenant_id'],kind)
 if status!=202:raise RuntimeError('TRANSITION_FAILED:'+kind)
 op=c.wait(admin,result['operation_id'],timeout=120)
 if op['status']!='Succeeded':raise RuntimeError('OPERATION_FAILED:'+kind)
 return op

def queue(t,hold=0):
 key='p2-probe-'+secrets.token_hex(8);job=native('queue',{'tenant_id':t['tenant_id'],'key':key,'hold':hold});return {'tenant_id':t['tenant_id'],'key':key,**job}

def wait_job(probe,wanted,timeout=35):
 deadline=time.monotonic()+timeout
 while time.monotonic()<deadline:
  value=native('queue-state',probe)
  if value['status']==wanted:return value
  time.sleep(.3)
 raise RuntimeError('QUEUE_STATE_TIMEOUT:'+wanted)

def scheduler(alpha_enabled):
 deadline=time.monotonic()+45
 while time.monotonic()<deadline:
  data=native('scheduler-state');mapped={x['site']:x['admitted'] for x in data['sites']}
  if mapped.get(tenants['alpha']['site_key']) is alpha_enabled and mapped.get(tenants['beta']['site_key']) is True:return {'native_running':data['native_running'],'at':data['at'],'alpha_admitted':mapped[tenants['alpha']['site_key']],'beta_admitted':mapped[tenants['beta']['site_key']]}
  time.sleep(1)
 raise RuntimeError('SCHEDULER_TIMEOUT')
try:
 admin=c.session('admin');sessions={};before={}
 for key in ('alpha','beta'):
  t=tenants[key];item=c.tenant(admin,t['tenant_id']);e.check(key+'-open-ended-active',item['lifecycle']=='Active' and item['valid_until'] is None,'Approved site is actually active without expiry/payment',{'tenant_id':item['tenant_id'],'valid_until':item['valid_until']})
  customer=login(t,'customer');tech=login(t,'technician');sessions[key]={'customer':customer,'technician':tech}
  r,d=boot(tech,t);e.check(key+'-technician-capability',r.status_code==200 and d['can_tech'] and not d['can_ops'],'Native technician can use Tech, not Operations',{'http':r.status_code,'can_tech':d.get('can_tech'),'can_ops':d.get('can_ops')})
  r,d=boot(customer,t);e.check(key+'-customer-not-staff',r.status_code==200 and not d['can_ops'] and not d['can_tech'],'Website customer has no staff capabilities despite all surfaces enabled',{'http':r.status_code,'can_ops':d.get('can_ops'),'can_tech':d.get('can_tech')})
  customer.headers['X-Frappe-CSRF-Token']=d['csrf_token'];customer.headers['Origin']=t['url']
  r=customer.post(t['url']+'/api/method/smart_helpdesk.staff_workspace.records',json={'doctype':'SHD Equipment'},timeout=30);e.check(key+'-direct-staff-denied',r.status_code==403,'Backend denies direct staff API independently of route UX',{'http':r.status_code})
  file=t['scope']['file'];r=customer.get(t['url']+file['url'],timeout=30);e.check(key+'-private-file-positive',r.status_code==200 and hashlib.sha256(r.content).hexdigest()==file['sha256'],'Authorized same-filename private file matches this tenant bytes',{'http':r.status_code,'sha256':hashlib.sha256(r.content).hexdigest()})
  before[key]=native('site-state',{'tenant_id':t['tenant_id']})
 alpha,beta=tenants['alpha'],tenants['beta'];e.check('same-file-path-distinct-data',alpha['scope']['file']['url']==beta['scope']['file']['url'] and alpha['scope']['file']['sha256']!=beta['scope']['file']['sha256'],'Same filename/path isolated by tenant namespace',{'relative_url':alpha['scope']['file']['url'],'different_hashes':True})
 for label,source,target in [('cp-owner-to-alpha',c.session(state['accounts']['alpha']['email'],password=state['accounts']['alpha']['password']),alpha),('cp-admin-to-alpha',admin,alpha),('alpha-customer-to-beta',sessions['alpha']['customer'],beta)]:
  attacker=requests.Session();attacker.trust_env=False;attacker.verify=str(c.root/'tls/ca.crt');attacker.cookies.set('sid',source.cookies.get('sid'),domain=urlparse(target['url']).hostname,path='/');r,d=boot(attacker,target)
  e.check(label,r.status_code==200 and d.get('user') is None and not d.get('can_ops'),'Foreign realm/site SID cannot authenticate even with same email',{'http':r.status_code,'user':d.get('user'),'can_ops':d.get('can_ops')})
 wrong=c.session(base=beta['url']);r=wrong.post(beta['url']+'/api/method/login',data={'usr':alpha['accounts']['customer']['email'],'pwd':alpha['accounts']['customer']['password']},timeout=30);e.check('same-email-wrong-tenant-password',r.status_code in (401,403),'Same customer email has a different credential in independent tenant DB',{'http':r.status_code})
 status,result,_=c.rpc(admin,'list_tenants',{'search':"%' OR 1=1 --"});e.check('search-literal',status==200 and not result['items'],'Search stays a bound literal, not SQL/wildcard injection',{'http':status,'items':len(result['items']) if result else None})
 active_job=queue(alpha,hold=8);deadline=time.monotonic()+30
 while time.monotonic()<deadline:
  job_state=native('queue-state',active_job)
  if job_state['stage']=='started':break
  time.sleep(.2)
 else:raise RuntimeError('RUNNING_PROBE_TIMEOUT')
 e.check('job-admitted-before-suspend',job_state['stage']=='started','Real native RQ job admitted before suspension',job_state)
 transition('suspend');paused=True
 for route in ('/ops/','/tech/','/portal/',alpha['scope']['file']['url']):
  r=sessions['alpha']['customer'].get(alpha['url']+route,timeout=30);e.check('paused-'+route,r.status_code==403,'Suspended tenant is blocked at actual HTTP/file ingress',{'http':r.status_code})
 running=wait_job(active_job,'finished');e.check('already-admitted-job-finishes',running['stage']=='finished','Existing native admitted job completes; transaction is not killed',running)
 denied=wait_job(queue(alpha),'failed');e.check('queued-job-denied',denied['stage'] is None,'Native before_job rejects new queued job after policy pause',denied)
 other=wait_job(queue(beta),'finished');e.check('other-site-job-continues',other['stage']=='finished','Beta worker path stays usable after Alpha denial',other)
 data=scheduler(False);e.check('scheduler-suspended-boundary',data['native_running'] and not data['alpha_admitted'] and data['beta_admitted'],'Live scheduler excludes Alpha only',data)
 after=native('site-state',{'tenant_id':alpha['tenant_id']});e.check('suspend-retains-data',after['db_exists'] and after['customer_count']==before['alpha']['customer_count'] and after['company_exists'],'Suspend retains database/company/customer rows',{'before':before['alpha'],'after':after})
 transition('resume');paused=False
 r,d=boot(sessions['alpha']['customer'],alpha);e.check('old-session-revoked',r.status_code==200 and d.get('user') is None,'Resume does not resurrect the cleared native SID',{'http':r.status_code,'user':d.get('user')})
 fresh=login(alpha,'customer');r=fresh.get(alpha['url']+alpha['scope']['file']['url'],timeout=30);e.check('fresh-login-after-resume',r.status_code==200 and hashlib.sha256(r.content).hexdigest()==alpha['scope']['file']['sha256'],'New login and retained private file work after resume',{'http':r.status_code,'hash_matches':True})
 data=scheduler(True);e.check('scheduler-resumed',data['native_running'] and data['alpha_admitted'] and data['beta_admitted'],'Both sites return to scheduler admission',data)
except Exception as ex:
 error=ex;(c.root/'operator/p5-admission-failure-private.txt').write_text(__import__('traceback').format_exc())
finally:
 try:
  if paused or (admin and c.tenant(admin,tenants['alpha']['tenant_id'])['lifecycle']=='Suspended'):transition('resume')
 except Exception as restore:error=restore
 e.finish('onboarding_admission.py',error,['Actual native RQ and scheduler boundaries; no ERP transaction modified by the probe. No source/credentials/policy weakening.']);c.close()
raise SystemExit(int(error is not None))
