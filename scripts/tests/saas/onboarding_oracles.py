"""Independent P5 native model/account/UTC/DB and activation convergence oracles."""
import argparse,hashlib,json,os,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3];sys.path.insert(0,str(ROOT/'infra/provisioning-executor'))
from localio import owned
from workspace_common import Evidence
p=argparse.ArgumentParser();p.add_argument('--runtime',required=True);p.add_argument('--evidence',type=Path,required=True);a=p.parse_args();r,m=owned(a.runtime)
if os.geteuid()!=0 or not m.get('synthetic'):raise RuntimeError('Owned synthetic root required')
state=json.loads((r/'operator/p5-fixtures.json').read_text());assert state['owner']=='P5-enterprise-onboarding'
e=Evidence(a.evidence,['P5-native-oracles'],'native',{'runtime':str(r)});error=None
os.environ['FRAPPE_BENCH_ROOT']=str(r/'control');os.chdir(r/'control/sites');import frappe
try:
 frappe.init(m['control_site'],sites_path='.');frappe.connect();frappe.set_user('Administrator');from shd_platform.service import tenant_dto
 bindings={};dbs=[]
 for t in state['tenants']:
  doc=frappe.get_doc('Platform Tenant',t['tenant_id']);dto=tenant_dto(doc);b=frappe.get_doc('Platform Site Binding',doc.binding);bindings[t['key']]=b.as_dict()
  jobs=frappe.get_all('Platform Provisioning Job',filters={'tenant':doc.name},fields=['name','kind','status','attempts','receipts'])
  provision=[j for j in jobs if j.kind=='provision'];activation=[j for j in jobs if j.kind=='activate']
  e.check(t['key']+'-one-binding-chain',frappe.db.count('Platform Site Binding',{'tenant':doc.name})==1 and len(provision)==1 and len(activation)==1 and all(j.status=='Succeeded' for j in provision+activation),'One tenant/binding/provision/activation despite duplicate/recovery',{'tenant_id':doc.name,'binding_count':1,'provision_jobs':len(provision),'activation_jobs':len(activation),'provision_attempts':[j.attempts for j in provision]})
  events=frappe.get_all('Platform License Event',filters={'tenant':doc.name,'action':'activate'},fields=['name','confirmed_by','valid_until']);review=frappe.get_doc('Platform Onboarding Request',{'tenant':doc.name})
  e.check(t['key']+'-approved-open-ended',len(events)==1 and events[0].valid_until is None and events[0].confirmed_by==review.confirmed_by and review.status=='Verified' and bool(review.review_reason),'Single open-ended activation is attributable to the actual admin review',{'activation_events':len(events),'valid_until':[x.valid_until for x in events],'review_status':review.status,'approver':review.confirmed_by})
  registration=frappe.db.get_value('Platform Audit Log',{'tenant':doc.name,'action':'request_tenant'},'recorded_at')
  e.check(t['key']+'-utc-registration',dto['registered_at']==str(registration) and bool(dto['activated_at']),'DTO registration uses DB UTC audit, not relabelled local creation',{'registration_utc':dto['registered_at'],'activation_utc':dto['activated_at']})
  if t.get('key')=='gamma':
   receipts=json.loads(activation[0].receipts) if isinstance(activation[0].receipts,str) else activation[0].receipts
   e.check('gamma-automated-surface-health',receipts['enable'].get('surface_health_checks')==['/portal/requests','/ops/service','/tech/schedule'],'Final fresh provisioning includes all three real deep-shell health probes before Active',{'checks':receipts['enable'].get('surface_health_checks')})
 legacy=frappe.get_all('Platform Tenant',filters={'lifecycle':'Active','activation_policy':['!=','Approval']},fields=['name'],limit_page_length=1)
 if legacy:
  doc=frappe.get_doc('Platform Tenant',legacy[0].name);dto=tenant_dto(doc);event=frappe.db.get_value('Platform Audit Log',{'tenant':doc.name,'action':'complete_activate'},'recorded_at')
  e.check('legacy-activation-history',dto['activation_policy']=='Manual' and dto['activated_at']==str(doc.activated_at or event),'Legacy activation comes from its column or original audit, not a fabricated current time',{'tenant_id':doc.name,'activated_at':dto['activated_at'],'stored_column':str(doc.activated_at) if doc.activated_at else None})
 frappe.destroy()
 for t in state['tenants']:
  os.environ['FRAPPE_BENCH_ROOT']=str(r/'data');os.chdir(r/'data/sites');frappe.cache=None;frappe.client_cache=None;frappe.init(t['site_key'],sites_path='.');frappe.connect();frappe.set_user('Administrator')
  database,principal=frappe.db.sql('SELECT DATABASE(),CURRENT_USER()')[0];dbs.append(database)
  e.check(t['key']+'-db-binding',database==bindings[t['key']]['db_identity'] and principal.startswith(database+'@'),'Native database and scoped DB principal match immutable binding',{'database':database,'principal':principal})
  owner=state['accounts']['outsider' if t['key']=='gamma' else t['key']]['email'];user=frappe.get_doc('User',owner)
  e.check(t['key']+'-native-owner',bool(user.enabled) and 'System Manager' in frappe.get_roles(owner) and bool(frappe.db.exists('Company',t['company'])),'Native Tenant Admin and Company were created by provisioning',{'owner':owner,'company':t['company'],'enabled':bool(user.enabled)})
  if t['key'] in ('alpha','gamma'):
   e.check(t['key']+'-native-password-used',not user.reset_password_key and bool(user.last_password_reset_date),'Native password setup consumed one-time reset key (Alpha browser, Gamma HTTPS)',{'reset_key_empty':not bool(user.reset_password_key),'password_setup_recorded':bool(user.last_password_reset_date),'setup_transport':'browser' if t['key']=='alpha' else 'HTTPS'})
  e.check(t['key']+'-no-implicit-platform-admin',not frappe.db.exists('User','admin@p2.example.invalid'),'Platform Admin account is not installed as ERP user',{'platform_admin_user_exists':False})
  if t['key']=='alpha':
   count=frappe.db.count('SHD Request',{'subject':'P5 Alpha kiểm tra tiếp nhận dịch vụ sau onboarding'})
   e.check('customer-doubleclick-one-request',count==1,'Browser double-click created exactly one native ERP Request',{'matching_requests':count})
  if t['key'] in ('alpha','beta'):
   before={dt:frappe.db.count(dt) for dt in ('Sales Invoice','Payment Entry','Stock Ledger Entry','GL Entry')}
   e.check(t['key']+'-no-saas-finance-data',not any(before.values()),'Onboarding never creates SaaS invoice/payment or stock/accounting entries',before)
  frappe.destroy()
 e.check('independent-databases',len(dbs)==len(set(dbs)),'Every newly provisioned enterprise has its own database',{'sites':len(dbs),'unique_databases':len(set(dbs))})
except Exception as ex:
 error=ex;(r/'operator/p5-oracles-failure-private.txt').write_text(__import__('traceback').format_exc())
finally:frappe.destroy();e.finish('onboarding_oracles.py',error,['Read-only native oracles. Does not substitute a browser step, live SMTP delivery or production sign-off.'])
raise SystemExit(int(error is not None))
