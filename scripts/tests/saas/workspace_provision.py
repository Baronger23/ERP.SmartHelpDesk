"""Create two NEW P4 tenants through P2, with persisted intent/recovery keys."""
import argparse,json,os,uuid
from pathlib import Path
from platform_client import PlatformClient
from workspace_common import Evidence

p=argparse.ArgumentParser();p.add_argument('--runtime',required=True);p.add_argument('--evidence',type=Path,required=True);args=p.parse_args()
c=PlatformClient(args.runtime)
if os.geteuid()!=0 or not c.marker['synthetic']:raise RuntimeError('Owned synthetic root required')
e=Evidence(args.evidence,['P4-fixtures','P2-provisioning'],'native/HTTPS',{'pool':c.marker['pool']});private=c.root/'operator/p4-fixtures.json'
state=json.loads(private.read_text()) if private.exists() else {'owner':'P4-operations-technician','synthetic':True,'tenants':[]}
if state.get('owner')!='P4-operations-technician':raise RuntimeError('Ownership mismatch')
def save():private.write_text(json.dumps(state,ensure_ascii=False,indent=2)+'\n');private.chmod(0o600)
error=None
try:
    owner,admin=c.session('owner'),c.session('admin');_,boot,_=c.rpc(owner,'bootstrap')
    for key,name in [('alpha','P4 Đông Á Synthetic'),('beta','P4 Tây Sơn Synthetic')]:
        t=next((x for x in state['tenants'] if x['key']==key),None)
        if not t:
            t={'key':key,'slug':'p4-'+key+'-'+uuid.uuid4().hex[:6],'register_key':str(uuid.uuid4()),'actions':{}};state['tenants'].append(t);save()
        if 'tenant_id' not in t:
            code,d,err=c.rpc(owner,'request_tenant',{'payload':{'slug':t['slug'],'display_name':name,'region':boot['region'],'profile':boot['profile']},'idempotency_key':t['register_key']},True)
            e.check(key+'-register',code in (200,201,202),'Real registration accepted',{'http':code,'error':err});t['tenant_id']=d['tenant_id'];save()
        for kind in ['confirm','activate']:
            current=c.tenant(admin,t['tenant_id'])
            done=current['provisioning_state']=='Ready' if kind=='confirm' else current['license_state']=='Active'
            if done:continue
            action=t['actions'].get(kind)
            if not action:
                action={'payload':{'tenant_id':t['tenant_id'],'kind':kind,'expected_version':current['version'],'reason':'P4 owned synthetic acceptance','reference':'P4 local synthetic activation'} if kind=='activate' else {'tenant_id':t['tenant_id'],'kind':kind,'expected_version':current['version'],'reason':'P4 owned synthetic acceptance'},'idempotency_key':str(uuid.uuid4())};t['actions'][kind]=action;save()
            code,op,err=c.rpc(admin,'request_operation',action,True)
            e.check(key+'-'+kind,code in (200,202),'P2 durable operation accepted',{'http':code,'error':err})
            outcome=c.wait(admin,op['operation_id']);e.check(key+'-'+kind+'-complete',outcome['status']=='Succeeded','Provision/activate succeeds',{'operation':op['operation_id'],'status':outcome['status'],'error':outcome.get('error_code')})
        current=c.tenant(admin,t['tenant_id']);t['url']=current['site_url'];t['site_key']=t['url'].split('://')[1].split(':')[0];save()
        e.check(key+'-active',current['provisioning_state']=='Ready' and current['lifecycle']=='Active' and current['license_state']=='Active','Provisioning Ready, lifecycle/license Active',{'tenant_id':t['tenant_id'],'url':t['url'],'lifecycle':current['lifecycle'],'provisioning_state':current['provisioning_state']})
except Exception as exc:error=exc
finally:
    save();c.close();e.finish('workspace_provision.py',error,['New P4 sites only; no P1/P2/P3 reset or fixture mutation. Private provisioning keys support recovery. Fixtures seeded separately.'])
raise SystemExit(int(error is not None))
