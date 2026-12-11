"""Real grant expiry changes the opaque client epoch; native data fails closed."""
import argparse, hashlib, json, os, secrets, time
from datetime import timedelta
from pathlib import Path
from workspace_common import WorkspaceClient, Evidence

p=argparse.ArgumentParser();p.add_argument('--runtime',required=True);p.add_argument('--evidence',required=True,type=Path);a=p.parse_args()
c=WorkspaceClient(a.runtime)
if os.geteuid()!=0 or not c.marker['synthetic']:raise RuntimeError('Owned synthetic root required')
e=Evidence(a.evidence,['P4-expiry-epoch'],'native-http',{'runtime':str(c.root)});error=None
try:
    c.operator('reload',{})
    import frappe
    from smart_helpdesk.api import execute
    from frappe.utils import now_datetime
    from frappe.utils.password import update_password
    t=c.fixtures()['tenants'][0];scope=t['scopes'][0]
    os.chdir(c.root/'data/sites');frappe.cache=None;frappe.client_cache=None;frappe.init(t['site_key'],sites_path='.');frappe.connect();frappe.set_user('Administrator')
    email='expiry-'+hashlib.sha256(a.evidence.name.encode()).hexdigest()[:8]+'@p4.example.invalid';password=secrets.token_urlsafe(24)
    frappe.get_doc({'doctype':'User','email':email,'first_name':'P4 Expiry Synthetic','user_type':'System User','send_welcome_email':0,'roles':[{'role':'AIS Dispatcher'}]}).insert();update_password(email,password)
    expiry=now_datetime()+timedelta(seconds=20)
    grant=execute('register',{'record_type':'SHD Access Grant','values':{**{k:scope[k] for k in ('company','customer','site')},'user':email,'resource_type':'All','actions':'read','valid_until':str(expiry)}},secrets.token_hex(16))['name'];frappe.db.commit();frappe.destroy()
    private=c.root/'operator'/('p4-'+a.evidence.name+'-private.json');private.write_text(json.dumps({'email':email,'password':password,'grant':grant}));private.chmod(0o600)
    s=c.session(email,base=t['url'],password=password)
    def boot():return s.get(t['url']+'/api/method/smart_helpdesk.staff_workspace.bootstrap',timeout=30).json()['message']['data']
    before=boot();s.headers['X-Frappe-CSRF-Token']=before['csrf_token']
    r,d,_=c.read(s,t,'record',{'doctype':'SHD Request','name':scope['requests'][7]})
    e.check('before-expiry',r.status_code==200,'New dedicated grant genuinely allows scoped read before expiry',{'http':r.status_code})
    time.sleep(21)
    after=boot();e.check('epoch-expired',before['authority_epoch']!=after['authority_epoch'] and before['roles']==after['roles'],'Grant expiry changes route epoch without changing the role',{'epoch_changed':before['authority_epoch']!=after['authority_epoch']})
    r,d,_=c.read(s,t,'record',{'doctype':'SHD Request','name':scope['requests'][7]})
    e.check('expired-direct-denied',r.status_code==403,'Known record denied under expired grant',{'http':r.status_code})
    r,d,_=c.read(s,t,'records',{'doctype':'SHD Request','limit':1})
    e.check('expired-list-empty',r.status_code==200 and not d['data']['items'],'List reveals no expired-scope rows',{'http':r.status_code,'items':len(d['data']['items']) if d else None})
except Exception as ex:error=ex
finally:e.finish('workspace_expiry.py',error,['Real wall-clock wait; no Windows/WSL clock adjustment. Dedicated expired synthetic grant retained as audit history.'])
raise SystemExit(int(error is not None))
