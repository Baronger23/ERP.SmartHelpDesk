"""Add a new final-journey stock item; never reset exploratory ledger history."""
import argparse,json,os,secrets
from pathlib import Path
from workspace_common import WorkspaceClient,Evidence
p=argparse.ArgumentParser();p.add_argument('--generation',type=int,choices=(1,3),default=1);p.add_argument('--runtime',required=True);p.add_argument('--evidence',required=True,type=Path);a=p.parse_args();c=WorkspaceClient(a.runtime);state=c.fixtures()
if os.geteuid()!=0 or not c.marker['synthetic']:raise RuntimeError('Owned synthetic root only')
e=Evidence(a.evidence,['P4-final-fixture'],'native',{'runtime':str(c.root)});err=None
try:
 import frappe
 from smart_helpdesk.api import execute
 for t in state['tenants']:
  slot='final_item' if a.generation==1 else 'final_item_v3'
  if t.get(slot):continue
  os.chdir(c.root/'data/sites');frappe.cache=None;frappe.client_cache=None;frappe.init(t['site_key'],sites_path='.');frappe.connect();frappe.set_user('Administrator');s=t['scopes'][0];item='P4-FINAL-PART' if a.generation==1 else 'P4-FINAL3-PART'
  if frappe.db.exists('Item',item):raise RuntimeError('Inspect existing uncheckpointed item before retry')
  frappe.get_doc({'doctype':'Item','item_code':item,'item_name':'P4 final '+t['key']+' synthetic part','item_group':'Products','stock_uom':'Nos','is_stock_item':1,'is_purchase_item':1,'is_sales_item':1}).insert()
  execute('register',{'record_type':'SHD Compatibility','values':{**{k:s[k] for k in ('company','customer','site')},'model':'P4 Pump A','item':item,'evidence':'P4 final synthetic compatibility, no real maintenance claim'}},secrets.token_hex(16))
  stock=frappe.get_doc({'doctype':'Stock Entry','stock_entry_type':'Material Receipt','company':t['company'],'items':[{'item_code':item,'t_warehouse':s['warehouses']['main'],'qty':1,'basic_rate':10000}]});stock.insert();stock.submit();frappe.db.commit()
  t[slot]=item;t['final_opening' if a.generation==1 else 'final_opening_v3']=stock.name
  private=c.root/'operator/p4-fixtures.json';private.write_text(json.dumps(state,ensure_ascii=False,indent=2)+'\n');private.chmod(0o600)
  e.check(t['key']+'-opening',stock.docstatus==1,'New item with one native opening, existing items and ledgers untouched',{'item':item,'voucher':stock.name})
  frappe.destroy();frappe.cache=None;frappe.client_cache=None
except Exception as ex:err=ex
finally:e.finish('workspace_final_fixture.py --generation '+str(a.generation),err)
raise SystemExit(int(err is not None))
