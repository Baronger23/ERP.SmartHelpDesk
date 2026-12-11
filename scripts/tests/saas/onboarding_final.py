"""Fresh P5 terminal outage/retry, automatic surface publication and retained archive.

HTTP/native evidence only. The completed Alpha browser journey is separate.
"""
import argparse,hashlib,json,os,pwd,grp,secrets,subprocess,sys,time,uuid
from pathlib import Path
from urllib.parse import parse_qs,urlsplit
from platform_client import PlatformClient
from workspace_common import Evidence
ROOT=Path(__file__).resolve().parents[3];sys.path.insert(0,str(ROOT/'infra/provisioning-executor'))
from localio import atomic_json
from permissions import site_permissions,tree
p=argparse.ArgumentParser();p.add_argument('--runtime',required=True);p.add_argument('--evidence',type=Path,required=True);a=p.parse_args();c=PlatformClient(a.runtime)
path=c.root/'operator/p5-fixtures.json';state=json.loads(path.read_text());assert os.geteuid()==0 and state['owner']=='P5-enterprise-onboarding'
e=Evidence(a.evidence,['P5-terminal-retry','P5-fresh-publication','P5-archive'],'http/native',{'runtime':str(c.root)});error=None;stopped=False;t=None
def control(action,payload):
 r=subprocess.run([sys.executable,str(ROOT/'scripts/tests/saas/platform_test_control.py'),action,'--runtime',str(c.root)],input=json.dumps(payload).encode(),capture_output=True,timeout=75)
 if r.returncode:raise RuntimeError('TEST_CONTROL_FAILED:'+action)
 return json.loads(r.stdout) if r.stdout.strip() else None
def start():
 r=subprocess.run(['/usr/bin/python3',str(ROOT/'infra/deploy/platform_local.py'),'start','--run-id',c.marker['run_id'],'--runtime',str(c.root)],capture_output=True,timeout=90)
 if r.returncode:raise RuntimeError('OWNED_START_FAILED')
def native_file(create=False):
 os.environ['FRAPPE_BENCH_ROOT']=str(c.root/'data');os.chdir(c.root/'data/sites');import frappe
 frappe.cache=None;frappe.client_cache=None;frappe.init(t['site_key'],sites_path='.');frappe.connect();frappe.set_user('Administrator')
 try:
  if create:
   f=frappe.get_doc({'doctype':'File','file_name':'p5-archive-sentinel.txt','is_private':1,'attached_to_doctype':'Company','attached_to_name':t['company'],'content':b'P5 archive retains enterprise private bytes\n'}).insert(ignore_permissions=True);frappe.db.commit();t['archive_file']={'name':f.name,'url':f.file_url};atomic_json(path,state)
  f=frappe.get_doc('File',t['archive_file']['name']);blob=Path(f.get_full_path()).read_bytes()
  return {'company_exists':bool(frappe.db.exists('Company',t['company'])),'file_exists':True,'sha256':hashlib.sha256(blob).hexdigest(),'users':frappe.db.count('User')}
 finally:
  frappe.destroy();site_permissions(c.root,t['site_key']);tree(c.root/'data/logs',pwd.getpwnam(c.marker['identities']['data']).pw_uid,grp.getgrnam(c.marker['groups']['data']).gr_gid,0o2770,0o660)
try:
 if any(x['key']=='gamma' for x in state['tenants']):raise RuntimeError('GAMMA_ALREADY_EXISTS_REVIEW_BEFORE_RESUME')
 owner=c.session(state['accounts']['outsider']['email'],password=state['accounts']['outsider']['password']);admin=c.session('admin')
 payload={'slug':'p5-gamma-'+secrets.token_hex(3),'display_name':'P5 Recovery Synthetic','region':'local','profile':'vn-vnd-1','activation_policy':'Approval','admin_email':state['accounts']['outsider']['email'],'contact_name':'P5 Gamma Synthetic','requirements':'Fresh final publication, terminal transport failure, retry and retained archive'}
 status,result,err=c.rpc(owner,'request_tenant',{'payload':payload,'idempotency_key':str(uuid.uuid4())},True)
 e.check('gamma-registration',status==201,'New owned enterprise waits for actual Admin review',{'http':status,'tenant_id':result and result['tenant_id']})
 dto=result['tenant'];t={'key':'gamma','tenant_id':dto['tenant_id'],'slug':dto['slug'],'company':dto['display_name'],'site_key':dto['slug']+'.'+c.marker['domain_suffix'],'url':'https://'+dto['slug']+'.'+c.marker['domain_suffix']+':'+str(c.marker['data_port']),'new_owner_password':secrets.token_urlsafe(32)};state['tenants'].append(t);atomic_json(path,state)
 control('stop-service',{'name':'executor'});stopped=True
 status,result,err=c.action(admin,t['tenant_id'],'confirm');e.check('approval-with-unavailable-executor',status==202,'Approval persists durable intent independently of executor availability',{'http':status,'operation_id':result and result['operation_id']})
 failed=c.wait(admin,result['operation_id'],timeout=600);dto=c.tenant(admin,t['tenant_id'])
 e.check('actual-terminal-failure',failed['status']=='Failed' and failed['attempts']==5 and dto['lifecycle']=='Failed' and dto['site_url'] is None,'Five real transport attempts reach Failed without exposing a tenant URL',{'status':failed['status'],'attempts':failed['attempts'],'tenant_lifecycle':dto['lifecycle'],'site_url':dto['site_url']})
 start();stopped=False
 status,retry,err=c.action(admin,t['tenant_id'],'retry');e.check('admin-explicit-retry',status==202 and retry['operation_id']==failed['operation_id'],'Admin retry keeps original failed operation and ownership',{'http':status,'operation_id':retry and retry['operation_id']})
 deadline=time.monotonic()+1200;last=None
 while time.monotonic()<deadline:
  dto=c.tenant(admin,t['tenant_id']);_,op,_=c.rpc(admin,'get_operation',{'operation_id':dto['operation_id']});now=[dto['lifecycle'],op['kind'],op['status'],op['step'],op['attempts']]
  if now!=last:print('GAMMA',now,flush=True);last=now
  if dto['lifecycle']=='Active':break
  if op['status'] in ('Failed','ManualReview'):raise RuntimeError('RETRY_FAILED:'+str(op['error_code']))
  time.sleep(2)
 else:raise RuntimeError('ACTIVE_TIMEOUT')
 e.check('fresh-automatic-active',dto['valid_until'] is None and op['kind']=='activate' and op['status']=='Succeeded','Fresh site automatically activates after final health gates with no operator hook repair/manual activate',{'tenant_id':dto['tenant_id'],'lifecycle':dto['lifecycle'],'valid_until':dto['valid_until']})
 for route in ('/portal/requests','/ops/service','/tech/schedule'):
  r=owner.get(t['url']+route,timeout=30);e.check('fresh-shell-'+route,r.status_code==200 and 'type="module"' in r.text,'Native hard-refresh deep route serves actual React shell',{'http':r.status_code,'route':route})
 resource=next(json.loads(p.read_text()) for p in (c.root/'broker/resources').glob('*.json') if '-result' not in p.name and json.loads(p.read_text()).get('tenant_id')==t['tenant_id'])
 invitation=json.loads((c.root/'broker/secrets'/(resource['binding_id']+'-account-setup.json')).read_text());token=parse_qs(urlsplit(invitation['setup_url']).query)['key'][0]
 guest=c.session(base=t['url']);r=guest.post(t['url']+'/api/method/frappe.core.doctype.user.user.update_password',data={'key':token,'new_password':t['new_owner_password'],'logout_all_sessions':1},timeout=45)
 e.check('native-http-account-setup',r.status_code==200,'Gamma uses real native one-time setup via HTTPS, distinct from Alpha browser evidence',{'http':r.status_code,'delivery':invitation['delivery']})
 fresh=c.session(state['accounts']['outsider']['email'],base=t['url'],password=t['new_owner_password']);r=fresh.get(t['url']+'/api/method/frappe.auth.get_logged_user',timeout=30)
 e.check('native-new-password-login',r.status_code==200 and r.json().get('message')==state['accounts']['outsider']['email'],'New password creates native tenant session',{'http':r.status_code,'user':r.json().get('message')})
 replay=c.session(base=t['url']).post(t['url']+'/api/method/frappe.core.doctype.user.user.update_password',data={'key':token,'new_password':secrets.token_urlsafe(32)},timeout=30)
 e.check('native-token-one-time',replay.status_code==410,'Consumed native setup key cannot be replayed',{'http':replay.status_code})
 before=native_file(True);config_before=hashlib.sha256((c.root/'data/sites'/t['site_key']/'site_config.json').read_bytes()).hexdigest()
 status,archive,err=c.action(admin,t['tenant_id'],'decommission');e.check('archive-admin-request',status==202,'Archive follows existing durable lifecycle, never database/file deletion',{'http':status})
 op=c.wait(admin,archive['operation_id'],timeout=180);dto=c.tenant(admin,t['tenant_id']);after=native_file()
 r=fresh.get(t['url']+'/private/files/p5-archive-sentinel.txt',timeout=30)
 e.check('archive-retains-data',op['status']=='Succeeded' and dto['lifecycle']=='Archived' and dto['site_url'] is None and before==after,'Archived enterprise keeps Company/users/private file and bytes',{'before':before,'after':after,'lifecycle':dto['lifecycle']})
 e.check('archive-unpublishes-session-files',r.status_code==421,'Archived ingress rejects even an authenticated pre-archive session/private URL',{'http':r.status_code})
 e.check('config-retained',(c.root/'data/sites'/t['site_key']/'site_config.json').is_file(),'Site configuration retained; license disable changes expected policy fields',{'config_retained':True,'before_sha256':config_before,'after_sha256':hashlib.sha256((c.root/'data/sites'/t['site_key']/'site_config.json').read_bytes()).hexdigest()})
except Exception as ex:
 error=ex;(c.root/'operator/p5-final-failure-private.txt').write_text(__import__('traceback').format_exc())
finally:
 if stopped:
  try:start()
  except Exception as restore:error=restore
 (e.root/'timeline.json').write_text(json.dumps(c.timeline,indent=2)+'\n');e.finish('onboarding_final.py',error,['HTTP/native only: Edge MCP protocol timed out after a bounded reconnect. Alpha prior browser registration/review/setup/login evidence retained. No database/site purge. Gamma kept as an archived retention fixture if completed.']);c.close()
raise SystemExit(int(error is not None))
