"""Read-only P2/P3 continuity, role catalogs and retained immutable assets."""
import argparse
import hashlib
import json
from pathlib import Path
from workspace_common import WorkspaceClient, Evidence
from portal_client import REPO

p=argparse.ArgumentParser();p.add_argument('--runtime',required=True);p.add_argument('--evidence',required=True,type=Path);a=p.parse_args()
c=WorkspaceClient(a.runtime);e=Evidence(a.evidence,['P4-assets','P2-continuity','P3-continuity','P4-role-matrix'],'native-http',{'runtime':str(c.root)});error=None
try:
    for t in c.fixtures()['tenants']:
        catalogs={}
        for who in ('manager','dispatcher','warehouse','purchasing','accountant','reviewer','fieldtech','readonly','approver'):
            s=c.tenant_session(t,who)
            boot=s.get(t['url']+'/api/method/smart_helpdesk.staff_workspace.bootstrap',timeout=30).json()['message']['data']
            catalogs[who]={k:boot[k] for k in ('roles','can_ops','can_tech','capabilities','native_read_types','commands')}
        (e.root/(t['key']+'-role-catalog.json')).write_text(json.dumps(catalogs,ensure_ascii=False,indent=2)+'\n')
        e.check(t['key']+'-catalogs',len(catalogs)==9,'Live native role catalog; actual grant/assignment/native permissions still checked on use',{'personas':list(catalogs)})
        s=c.tenant_session(t,'manager')
        for route in ('/ops/','/ops/service','/ops/dispatch','/ops/records/SHD%20Work%20Order','/tech/','/tech/schedule','/tech/work/t4nbbsj8oa' if t['key']=='alpha' else '/tech/knowledge','/portal/','/desk/','/shd_work','/desk/smart-helpdesk'):
            r=s.get(t['url']+route,timeout=30)
            e.check(t['key']+'-shell-'+route,r.status_code==200,'Enabled same-origin deep shell / preserved native fallback',{'http':r.status_code})
        old=json.loads((REPO/'docs/evidence/runs/2026-12-10-p4-build-003/source-manifest-end.json').read_text())['bundle_sha256']
        retained=0
        for path,expected in old.items():
            if '/public/ops/assets/' not in path and '/public/tech/assets/' not in path:continue
            asset='/assets/smart_helpdesk/'+path.split('/public/',1)[1]
            r=s.get(t['url']+asset,timeout=30)
            if r.status_code!=200 or hashlib.sha256(r.content).hexdigest()!=expected:raise RuntimeError('RETAINED_ASSET_MISMATCH:'+asset)
            retained+=1
        e.check(t['key']+'-retained-assets',retained>10,'Old hashed lazy chunks remain byte-identical after newer build',{'verified_files':retained})
    p3=json.loads((c.root/'operator/p3-fixtures.json').read_text())
    for t in p3['tenants']:
        account=t['accounts']['approver'];s=c.session(account['email'],base=t['url'],password=account['password'])
        r=s.get(t['url']+'/api/method/smart_helpdesk.portal_workspace.bootstrap',timeout=30);boot=r.json()['message']['data'];s.headers['X-Frappe-CSRF-Token']=boot['csrf_token']
        r=s.post(t['url']+'/api/method/smart_helpdesk.portal_workspace.requests',json={'offset':0,'limit':20},timeout=30)
        e.check('p3-'+t['key']+'-requests',r.status_code==200,'Existing P3 account/site still reads current scoped projection without reset',{'http':r.status_code})
        r=s.get(t['url']+'/portal/requests',timeout=30)
        e.check('p3-'+t['key']+'-shell',r.status_code==200 and 'type="module"' in r.text,'Existing P3 shell still serves current bundle',{'http':r.status_code})
    r=c.session('admin').get(c.base+'/console/',timeout=30)
    e.check('p2-console',r.status_code==200 and 'type="module"' in r.text,'Control Plane Console retained independently',{'http':r.status_code})
except Exception as ex:error=ex
finally:e.finish('workspace_surface_checks.py',error,['Read-only P3 continuity; does not undo prior revoked grants or rerun P3 destructive fixtures. Old P4 hashed assets retained, no cleanup performed.'])
raise SystemExit(int(error is not None))
