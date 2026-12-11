"""P5 owned synthetic setup/migration; no HTTP exposure or production targets."""
import argparse,contextlib,hashlib,json,os,secrets,signal,subprocess,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3];sys.path.insert(0,str(ROOT/'infra/provisioning-executor'))
from localio import owned,atomic_json
from workspace_common import Evidence
p=argparse.ArgumentParser();p.add_argument('action',choices=['prepare','summary']);p.add_argument('--runtime',required=True);p.add_argument('--evidence',type=Path,required=True);a=p.parse_args()
root,marker=owned(a.runtime)
if os.geteuid()!=0 or not marker.get('synthetic'):raise RuntimeError('Owned synthetic root operator required')
e=Evidence(a.evidence,['P5-migration','P5-prerequisites'],'native',{'runtime':str(root)});error=None
private=root/'operator/p5-private';private.mkdir(mode=0o700,exist_ok=True)
os.environ['FRAPPE_BENCH_ROOT']=str(root/'control');os.chdir(root/'control/sites')
import frappe
frappe.init(marker['control_site'],sites_path='.');frappe.connect();frappe.set_user('Administrator')
try:
 from shd_platform.schema import MODELS
 active=frappe.db.sql("SELECT name FROM `tabPlatform Provisioning Job` WHERE status IN ('Queued','Running')",pluck=True)
 e.check('idle-before-migration',not active,'No active operation may be interrupted',{'active_operations':len(active)})
 if a.action=='prepare':
  before={name:frappe.db.sql('SELECT * FROM `tab'+name+'` ORDER BY name',as_dict=True) for name in MODELS}
  native_users=frappe.db.count('User')
  for name in ('provisioning-worker','executor','control-web'):
   pid_path=root/(name+'.pid')
   if pid_path.exists():
    pid=int(pid_path.read_text());process=Path('/proc')/str(pid)/'cwd'
    if process.exists():
     if not process.resolve().is_relative_to(root):raise RuntimeError('PID_OWNERSHIP_MISMATCH')
     os.killpg(pid,signal.SIGTERM)
     for _ in range(100):
      if not process.exists():break
      time.sleep(.1)
     else:raise RuntimeError('SERVICE_STOP_TIMEOUT')
    pid_path.unlink(missing_ok=True)
  backup=private/('cp-backup-'+a.evidence.name);backup.mkdir(mode=0o700,exist_ok=False)
  from frappe.utils.backups import BackupGenerator
  with (private/'migration-private.txt').open('a') as log,contextlib.redirect_stdout(log),contextlib.redirect_stderr(log):
   generator=BackupGenerator(frappe.conf.db_name,frappe.conf.db_user,frappe.conf.db_password,backup_path=str(backup),db_socket=frappe.conf.db_socket,db_host=frappe.conf.db_host,db_port=frappe.conf.db_port,db_type=frappe.conf.db_type)
   generator.get_backup(older_than=0,ignore_files=False,force=True)
  artifacts={x.name:{'bytes':x.stat().st_size,'sha256':hashlib.sha256(x.read_bytes()).hexdigest()} for x in backup.iterdir() if x.is_file()}
  for x in backup.iterdir():
   if x.is_file():x.chmod(0o600)
  e.check('cp-backup',len(artifacts)>=2,'Private CP DB/config/files backup before additive metadata migration',{'private_directory':str(backup),'artifacts':artifacts})
  from frappe.migrate import SiteMigration
  with (private/'migration-private.txt').open('a') as log,contextlib.redirect_stdout(log),contextlib.redirect_stderr(log):SiteMigration(skip_search_index=True).run(marker['control_site'])
  frappe.init(marker['control_site'],sites_path='.');frappe.connect();frappe.set_user('Administrator')
  changed=[]
  for name,rows in before.items():
   after=frappe.db.sql('SELECT * FROM `tab'+name+'` ORDER BY name',as_dict=True)
   original_keys=set(rows[0]) if rows else set()
   projected=[{k:v for k,v in row.items() if k in original_keys} for row in after]
   if projected!=rows:changed.append(name)
  e.check('existing-record-preservation',not changed and frappe.db.count('User')==native_users,'Every existing platform row/column and User count preserved',{'platform_tables':len(before),'unexpected_changes':changed,'users_before':native_users,'users_after':frappe.db.count('User')})
  state_path=root/'operator/p5-fixtures.json'
  if state_path.exists():
   state=json.loads(state_path.read_text())
   if state.get('owner')!='P5-enterprise-onboarding':raise RuntimeError('P5_OWNERSHIP_MISMATCH')
  else:
   state={'owner':'P5-enterprise-onboarding','accounts':{},'tenants':[]}
   from frappe.utils.password import update_password
   for role in ('alpha','beta','outsider'):
    email='p5-'+role+'@p5.example.invalid'
    if frappe.db.exists('User',email):raise RuntimeError('EXISTING_UNOWNED_ACCOUNT')
    password=secrets.token_urlsafe(30)
    frappe.get_doc({'doctype':'User','email':email,'first_name':'P5 '+role,'user_type':'Website User','send_welcome_email':0,'roles':[{'role':'SHD Tenant Owner'}]}).insert(ignore_permissions=True)
    update_password(email,password);state['accounts'][role]={'email':email,'password':password}
   frappe.db.commit();atomic_json(state_path,state)
  pool=frappe.get_doc('Platform Pool',marker['pool'])
  count=frappe.db.count('Platform Tenant',{'lifecycle':['!=','Archived']})
  e.check('applicants-and-capacity',len(state['accounts'])==3 and count<pool.capacity,'Dedicated CP applicant accounts and free synthetic capacity',{'accounts':list(state['accounts']),'existing_non_archived':count,'pool_capacity':pool.capacity})
 else:
  e.check('cp-summary',True,'Bounded platform state without credentials',{'tenants':frappe.db.get_all('Platform Tenant',fields=['name','slug','lifecycle','provisioning_state','activation_policy']),'jobs':frappe.db.get_all('Platform Provisioning Job',fields=['name','kind','status','step','attempts'])})
except Exception as ex:
 error=ex
 (private/('failure-'+a.evidence.name+'.txt')).write_text(__import__('traceback').format_exc())
finally:
 frappe.destroy()
 # Root-only migration/native logging may create fresh 0600 log files.
 # Restore the existing UID policy only in CP working folders, not configs,
 # source symlinks, operator backups or unrelated Data Plane paths.
 if marker.get('identities'):
  import pwd,grp
  from permissions import tree
  gid=grp.getgrnam(marker['groups']['control']).gr_gid
  tree(root/'control/logs',pwd.getpwnam(marker['identities']['control']).pw_uid,gid,0o2770,0o660)
  for folder in ('logs','locks','private','public'):
   target=root/'control/sites'/marker['control_site']/folder
   if target.exists():tree(target,pwd.getpwnam(marker['identities']['executor']).pw_uid,gid,0o2770,0o660)
 e.finish('onboarding_operator.py '+a.action,error,['Private backup and applicant credentials remain outside Git. Native migration preserves platform records; no Data Plane migration/reset.'])
raise SystemExit(int(error is not None))
