"""P5-only post-provision role/scope fixtures via existing native SHD commands."""
import argparse,hashlib,json,os,secrets,sys
from datetime import timedelta
from pathlib import Path
from workspace_common import Evidence
ROOT=Path(__file__).resolve().parents[3];sys.path.insert(0,str(ROOT/'infra/provisioning-executor'))
from localio import owned,atomic_json
from permissions import site_permissions,tree
p=argparse.ArgumentParser();p.add_argument('--runtime',required=True);p.add_argument('--evidence',type=Path,required=True);p.add_argument('--resume',action='store_true');a=p.parse_args();root,marker=owned(a.runtime)
if os.geteuid()!=0 or not marker.get('synthetic'):raise RuntimeError('Owned synthetic root required')
path=root/'operator/p5-fixtures.json';state=json.loads(path.read_text())
if state.get('owner')!='P5-enterprise-onboarding' or len(state['tenants'])<2:raise RuntimeError('P5 fixture ownership required')
e=Evidence(a.evidence,['P5-surfaces','P5-isolation-fixtures'],'native',{'runtime':str(root)});error=None;import frappe
from frappe.utils import now_datetime
from frappe.utils.password import update_password
from smart_helpdesk.api import execute

def call(command,**payload):return execute(command,payload,'p5-fixture-'+secrets.token_hex(12))
def master(dt,**values):return call('register',record_type=dt,values=values)['name']
try:
 for t in state['tenants']:
  if t['key'] not in ('alpha','beta'):continue
  if t.get('scope'):
   if not a.resume:raise RuntimeError('Fixture exists; never reset')
   e.check(t['key']+'-preserved-fixture',True,'Existing owned fixture preserved; no replay',{'site':t['site_key']});continue
  site=t['site_key'];cfg=json.loads((root/'data/sites'/site/'site_config.json').read_text())
  if cfg.get('shd_platform_tenant')!=t['tenant_id'] or cfg.get('shd_platform_license_state')!='Active' or cfg.get('shd_platform_valid_until'):raise RuntimeError('ACTIVE_OPEN_ENDED_BINDING_REQUIRED')
  os.environ['FRAPPE_BENCH_ROOT']=str(root/'data');os.chdir(root/'data/sites');frappe.cache=None;frappe.client_cache=None;frappe.init(site,sites_path='.');frappe.connect();frappe.set_user('Administrator')
  counts={dt:frappe.db.count(dt) for dt in ('Customer','SHD Site','SHD Equipment','SHD Request')}
  e.check(t['key']+'-clean-bootstrap',not any(counts.values()),'Automatic provisioning creates no demo Customer/Equipment/Request',counts)
  e.check(t['key']+'-react-flags',all(cfg.get(k) for k in ('shd_react_portal','shd_react_operations','shd_react_technician')) and cfg['shd_tenant_display_name']==t['company'],'All three surface flags and branding provisioned automatically',{'brand':cfg.get('shd_tenant_display_name'),'flags_enabled':True})
  accounts={}
  for who,role,system in [('customer','AIS Customer Portal',False),('technician','AIS Field Technician',True)]:
   email=who+'@p5.example.invalid';password=secrets.token_urlsafe(30)
   if frappe.db.exists('User',email):raise RuntimeError('UNEXPECTED_PREEXISTING_USER')
   frappe.get_doc({'doctype':'User','email':email,'first_name':'P5 '+t['key']+' '+who,'user_type':'System User' if system else 'Website User','send_welcome_email':0,'roles':[{'role':role}]}).insert(ignore_permissions=True)
   update_password(email,password);accounts[who]={'email':email,'password':password}
  customer=frappe.get_doc({'doctype':'Customer','customer_name':'P5 Customer','customer_type':'Company','customer_group':'Commercial','territory':'All Territories'}).insert().name
  common={'company':t['company'],'customer':customer};site_id=master('SHD Site',**common,title='P5 '+t['key']+' industrial site',address='Synthetic '+t['key']+' site');common['site']=site_id
  equipment=master('SHD Equipment',**common,equipment_code='P5-PUMP',model='P5 '+t['key']+' Pump',serial_number='P5-'+t['key']+'-SERIAL')
  now=now_datetime();start=now-timedelta(days=2);end=now+timedelta(days=90)
  policy={'anchor':'received_at','timezone':'Asia/Ho_Chi_Minh','calendar':'24x7','response_minutes':30,'restoration_minutes':240,'pause_policy':'No pause','callback_window_hours':24}
  agreement=master('SHD Agreement',**common,title='P5 '+t['key']+' maintenance',equipment=equipment,service_type='Repair',valid_from=str(start),valid_until=str(end),policy=policy);call('activate',record_type='SHD Agreement',name=agreement)
  for who in accounts:master('SHD Access Grant',**common,user=accounts[who]['email'],resource_type='All',actions='read,operate')
  for right in ('Accept','Approve Cost'):master('SHD Contact Authority',**common,user=accounts['customer']['email'],authority=right,amount_limit=10000000,valid_from=str(start),valid_until=str(end))
  technician=master('SHD Technician',**common,user=accounts['technician']['email'],skills=['P5-maintenance'],available_from=str(start),available_until=str(end))
  content=('P5 '+t['key']+' isolated private evidence\n').encode();file=frappe.get_doc({'doctype':'File','file_name':'p5-report.txt','is_private':1,'attached_to_doctype':'SHD Equipment','attached_to_name':equipment,'content':content}).insert(ignore_permissions=True)
  t['accounts']=accounts;t['scope']={**common,'equipment':equipment,'agreement':agreement,'technician':technician,'file':{'name':file.name,'url':file.file_url,'sha256':hashlib.sha256(content).hexdigest()}}
  frappe.db.commit();frappe.destroy();site_permissions(root,site);atomic_json(path,state)
  e.check(t['key']+'-role-fixtures',True,'Scoped native users and SHD master records created only after clean bootstrap verified',{'site':site,'customer':customer,'equipment_code':'P5-PUMP','serial':'P5-'+t['key']+'-SERIAL','roles':list(accounts),'file_url':file.file_url})
except Exception as ex:
 error=ex
 try:frappe.db.rollback()
 except Exception:pass
 (root/'operator/p5-fixtures-failure-private.txt').write_text(__import__('traceback').format_exc())
finally:
 frappe.destroy()
 if marker.get('identities'):
  import pwd,grp
  tree(root/'data/logs',pwd.getpwnam(marker['identities']['data']).pw_uid,grp.getgrnam(marker['groups']['data']).gr_gid,0o2770,0o660)
 e.finish('onboarding_fixtures.py',error,['Synthetic role/scope fixtures are separate from provisioning: initial clean counts verified before seeding. No existing P2/P3/P4 records or business handlers modified.'])
raise SystemExit(int(error is not None))
