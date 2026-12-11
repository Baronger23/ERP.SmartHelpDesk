"""Native P4-only setup. No resets; SHD state uses existing business commands."""
import argparse,json,os,secrets,signal,sys,hashlib
from pathlib import Path
from datetime import timedelta

REPO=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(REPO/'infra/provisioning-executor'))
from localio import owned
from workspace_common import Evidence
p=argparse.ArgumentParser();p.add_argument('--runtime',required=True);p.add_argument('--evidence',required=True,type=Path);args=p.parse_args()
root,marker=owned(args.runtime)
if os.geteuid()!=0 or not marker['synthetic']:raise RuntimeError('Owned root synthetic setup required')
private=root/'operator/p4-fixtures.json';state=json.loads(private.read_text())
if state.get('owner')!='P4-operations-technician' or len(state['tenants'])!=2:raise RuntimeError('P4 ownership required')
if state.get('seeded'):raise RuntimeError('Existing fixture must not be reset')
e=Evidence(args.evidence,['P4-fixtures'],'native',{'pool':marker['pool']});error=None
import frappe
from frappe.utils import now_datetime
from frappe.utils.password import update_password
from smart_helpdesk.api import execute

def save():private.write_text(json.dumps(state,ensure_ascii=False,indent=2)+'\n');private.chmod(0o600)
def call(command,**payload):return execute(command,payload,'p4-seed-'+secrets.token_hex(14))
def master(dt,**values):return call('register',record_type=dt,values=values)['name']
PERSONAS={
 'manager':['AIS Service Manager','Stock Manager','Purchase Manager','Accounts Manager'],
 'dispatcher':['AIS Dispatcher'],'warehouse':['AIS Warehouse Keeper','Stock User'],
 'purchasing':['AIS Purchasing','Purchase User'],'accountant':['AIS Billing Accountant','Accounts User'],
 'reviewer':['AIS Knowledge Reviewer'],'technician':['AIS Field Technician'],
 'othertech':['AIS Field Technician'],'racetech':['AIS Field Technician'],
 'readonly':['AIS Dispatcher'],'revokable':['AIS Dispatcher'],
 'approver':['AIS Customer Portal'],'viewer':['AIS Customer Portal'],'other':['AIS Customer Portal'],
}
try:
 for t in state['tenants']:
  if t.get('seeded'):continue
  cfgpath=root/'data/sites'/t['site_key']/'site_config.json';cfg=json.loads(cfgpath.read_text())
  if cfg.get('shd_platform_tenant')!=t['tenant_id'] or cfg.get('shd_platform_license_state')!='Active':raise RuntimeError('Binding mismatch')
  os.chdir(root/'data/sites');frappe.cache=None;frappe.client_cache=None;frappe.init(t['site_key'],sites_path='.');frappe.connect();frappe.set_user('Administrator')
  e.check(t['key']+'-empty',frappe.db.count('Customer')==0 and frappe.db.count('SHD Request')==0,'New P4 bootstrap contains no business fixtures',{'customers':frappe.db.count('Customer'),'requests':frappe.db.count('SHD Request')})
  company=frappe.get_all('Company',pluck='name')[0];t['company']=company;accounts={};now=now_datetime();begin=now-timedelta(days=1);end=now+timedelta(days=30)
  for key,assigned in PERSONAS.items():
   email=key+'@p4.example.invalid';password=secrets.token_urlsafe(24);customer=key in ('approver','viewer','other')
   frappe.get_doc({'doctype':'User','email':email,'first_name':'P4 '+key.title(),'user_type':'Website User' if customer else 'System User','send_welcome_email':0,'roles':[{'role':r} for r in assigned]}).insert()
   update_password(email,password);frappe.defaults.set_user_default('Company',company,email);accounts[key]={'email':email,'password':password}
  t['accounts']=accounts
  master('SHD Access Grant',company=company,user=accounts['manager']['email'],resource_type='All',actions='read,operate')
  for code,stock in [('P4-PART',1),('P4-RACE',1),('P4-LABOR',0)]:
   frappe.get_doc({'doctype':'Item','item_code':code,'item_name':code+' '+t['key']+' synthetic','item_group':'Products' if stock else 'Services','stock_uom':'Nos','is_stock_item':stock,'is_purchase_item':stock,'is_sales_item':1}).insert()
  price=frappe.get_doc({'doctype':'Price List','price_list_name':'P4 Selling VND','currency':'VND','selling':1,'buying':0,'enabled':1}).insert().name;t['price_list']=price
  t['supplier']=frappe.get_doc({'doctype':'Supplier','supplier_name':'P4 Supplier '+t['key'],'supplier_group':'All Supplier Groups','supplier_type':'Company','default_currency':'VND'}).insert().name
  scopes=[]
  for key in ('A','B'):
   customer=frappe.get_doc({'doctype':'Customer','customer_name':'P4 Customer '+key,'customer_type':'Company','customer_group':'Commercial','territory':'All Territories','default_price_list':price}).insert().name
   common={'company':company,'customer':customer};site=master('SHD Site',**common,title='P4 '+t['key']+' Site '+key,address='Owned synthetic industrial site');common['site']=site
   equipment=master('SHD Equipment',**common,equipment_code='P4-PUMP-'+key,model='P4 Pump '+key,serial_number='P4-'+t['key']+'-'+key)
   policy={'anchor':'received_at','timezone':'Asia/Ho_Chi_Minh','calendar':'24x7','response_minutes':30,'restoration_minutes':240,'pause_policy':'No pause','callback_window_hours':24}
   agreement=master('SHD Agreement',**common,title='P4 Service '+key,equipment=equipment,service_type='Repair',valid_from=str(begin),valid_until=str(end),policy=policy);call('activate',record_type='SHD Agreement',name=agreement)
   warehouses={}
   for suffix,rejected in [('main',0),('van',0),('rejected',1),('race',0)]:
    warehouses[suffix]=frappe.get_doc({'doctype':'Warehouse','warehouse_name':'P4 '+key+' '+suffix,'company':company,'is_group':0,'is_rejected_warehouse':rejected}).insert().name
   for item in ['P4-PART','P4-RACE']:master('SHD Compatibility',**common,model='P4 Pump '+key,item=item,evidence='P4 owned synthetic item/model pairing for acceptance')
   for item,wh,qty in [('P4-PART',warehouses['main'],1),('P4-RACE',warehouses['race'],1)]:
    doc=frappe.get_doc({'doctype':'Stock Entry','stock_entry_type':'Material Receipt','company':company,'items':[{'item_code':item,'t_warehouse':wh,'qty':qty,'basic_rate':10000}]});doc.insert();doc.submit()
   grants={}
   def grant(persona,resource='All',actions='read,operate',warehouse=None):
    values={**common,'user':accounts[persona]['email'],'resource_type':resource,'actions':actions}
    if warehouse:values['warehouse']=warehouse
    name=master('SHD Access Grant',**values);grants.setdefault(persona,[]).append(name);return name
   if key=='A':
    for who in ['dispatcher','accountant','reviewer','revokable']:grant(who)
    grant('readonly','All','read')
    for who in ['warehouse','purchasing','technician','racetech']:
     grant(who,'Service');grant(who,'Knowledge','read')
     for wh in warehouses.values():grant(who,'Inventory',warehouse=wh)
    for who in ['approver','viewer']:grant(who)
    for right in ['Accept','Approve Cost']:master('SHD Contact Authority',**common,user=accounts['approver']['email'],authority=right,amount_limit=10000000,valid_from=str(begin),valid_until=str(end))
   else:
    grant('other');grant('othertech','Service');grant('othertech','Inventory',warehouse=warehouses['main']);grant('othertech','Knowledge','read')
   pm=master('SHD PM Plan',**common,equipment=equipment,service_owner=accounts['dispatcher']['email'],interval_days=30,first_due=str(now.date()),checklist=[{'key':'pressure','label':'Áp suất thử','unit':'bar','min':0,'max':10},{'key':'visual','label':'Kiểm tra ngoại quan'}])
   call('activate',record_type='SHD PM Plan',name=pm)
   persona='approver' if key=='A' else 'other';frappe.set_user(accounts[persona]['email']);requests=[]
   for n in range(21 if key=='A' else 3):
    at=str(now_datetime());requests.append(call('receive_request',**common,equipment=equipment,subject=f'P4 {t["key"]} scope {key} synthetic {n+1:02}',reported_at=at,received_at=at)['name'])
   frappe.set_user('Administrator')
   scopes.append({**common,'key':key,'equipment':equipment,'agreement':agreement,'pm_plan':pm,'warehouses':warehouses,'requests':requests,'grants':grants})
  t['scopes']=scopes
  for who in ['technician','othertech','racetech']:
   master('SHD Technician',company=company,user=accounts[who]['email'],skills=['P4-pump'],available_from=str(begin),available_until=str(end))
  # Authors and reviewers remain distinct; no RAG/provider/index call.
  a=scopes[0];knowledge=master('SHD Knowledge',**{k:a[k] for k in ('company','customer','site')},title='P4 '+t['key']+' Pump SOP',model='P4 Pump A',document_version='1',source_reference='P4-owned-synthetic-SOP',effective_from=str(begin),effective_until=str(end),content='P4 '+t['key']+' synthetic pressure inspection SOP.')
  frappe.set_user(accounts['reviewer']['email']);call('activate',record_type='SHD Knowledge',name=knowledge);frappe.set_user('Administrator');t['knowledge']=knowledge
  frappe.client_cache.delete_value('app_hooks');frappe.clear_cache();frappe.db.commit();frappe.destroy();frappe.cache=None;frappe.client_cache=None
  cfg.update(shd_react_portal=1,shd_react_operations=1,shd_react_technician=1);cfgpath.write_text(json.dumps(cfg,indent=2)+'\n')
  t['seeded']=True;save();e.check(t['key']+'-seeded',True,'Owned native masters/opening ledgers and SHD commands seeded',{'site':t['site_key'],'roles':list(PERSONAS),'customer_scopes':2,'requests':24})
 state['seeded']=True;save()
 pid=int((root/'data-web.pid').read_text())
 if Path(f'/proc/{pid}/cwd').resolve()!=root/'data/sites':raise RuntimeError('Owned PID mismatch')
 os.kill(pid,signal.SIGHUP)
except Exception as exc:
 error=exc
 if getattr(frappe.local,'db',None):frappe.db.rollback()
finally:
 save();e.finish('workspace_fixtures.py',error,['Only new P4 owned sites. Native master/opening stock setup; SHD state through existing commands. No provider AI, gateway, reset or shared-site mutation.'])
manifest={'owner':state['owner'],'tenants':[{k:v for k,v in t.items() if k in ('key','tenant_id','site_key','url','company','scopes','seeded','knowledge','price_list','supplier')}|{'personas':{k:{'email':v['email'],'roles':PERSONAS[k]} for k,v in t.get('accounts',{}).items()}} for t in state['tenants']]}
(args.evidence/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n')
raise SystemExit(int(error is not None))
