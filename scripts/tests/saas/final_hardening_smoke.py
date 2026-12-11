"""Current candidate HTTP/native smoke and all four served production manifests."""
import argparse
import hashlib
import json
import os
import signal
import sys
from pathlib import Path

ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/'scripts/demo'))
from saas import load,database
from platform_client import PlatformClient
from workspace_common import Evidence


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--runtime',type=Path,required=True);p.add_argument('--evidence',type=Path,required=True);a=p.parse_args()
    root,marker,_,state=load(a.runtime)
    e=Evidence(a.evidence,['FP02','FP03','FP04'],'http/native/production-assets',{'runtime':str(root)})
    client=PlatformClient(root);error=None
    try:
        # Code reload is limited to the exact owned web services; no other pool
        # or Edge process is stopped, restarted, focused or signalled.
        for plane in ('control','data'):
            pid=int((root/(plane+'-web.pid')).read_text())
            argv=Path(f'/proc/{pid}/cmdline').read_bytes()
            if str(root).encode() not in argv or b'gunicorn' not in argv:raise RuntimeError('WEB_PROCESS_OWNERSHIP_MISMATCH')
            os.kill(pid,signal.SIGHUP)
        import time
        time.sleep(2)
        applicant=json.loads((root/'operator/applicant-acceptance-2026-12-11-applicant-003.json').read_text())
        owner=client.session(applicant['email'],password=applicant['password'])
        result=owner.post(client.base+'/api/method/shd_platform.applicants.complete',json={},timeout=30)
        with database(root,marker,'control',marker['control_site']) as f:
            count=f.db.count('Has Role',{'parent':applicant['email'],'role':'SHD Tenant Owner'})
            old=f.db.get_value('User',applicant['email'],'shd_applicant_verified_at')
        e.check('FP02-completion-replay',result.status_code==200 and count==1,'Verified completion is idempotent with one fixed role',{'http':result.status_code,'owner_role_count':count})
        response=owner.put(client.base+'/api/resource/User/'+applicant['email'],json={'shd_applicant_verified_at':'2000-01-01 00:00:00'},timeout=30)
        with database(root,marker,'control',marker['control_site']) as f:
            unchanged=f.db.get_value('User',applicant['email'],'shd_applicant_verified_at')==old
        e.check('FP02-verification-field-protected',response.status_code in (403,417) and unchanged,'Applicant cannot edit server verification state through native REST',{'http':response.status_code,'unchanged':unchanged})
        with database(root,marker,'control',marker['control_site']) as f:
            from shd_platform.applicants import pending
            e.check('FP02-current-bootstrap-state',not pending(applicant['email']),'Completed Owner has no pending-registration state',{'pending':pending(applicant['email'])})
        all_assets=[]
        surfaces=[(client.base,'/console/','apps/shd_platform/shd_platform/public/console')]
        ais=next(t for t in state['tenants'] if t['key']=='ais')
        bms=next(t for t in state['tenants'] if t['key']=='bms')
        surfaces += [(ais['url'],'/'+folder+'/', 'apps/smart_helpdesk/smart_helpdesk/public/'+folder) for folder in ('portal','ops','tech')]
        for base,route,folder in surfaces:
            session=client.session()
            response=session.get(base+route,timeout=30)
            e.check('FP03-shell-'+route.strip('/'),response.status_code==200 and 'Smart HelpDesk' in response.text,'Production shell responds over trusted local HTTPS',{'route':route,'http':response.status_code})
            manifest=json.loads((ROOT/folder/'.vite/manifest.json').read_text())
            paths={v['file'] for v in manifest.values()}
            for value in manifest.values():paths.update(value.get('css',[]))
            prefix='/assets/shd_platform/console/' if route=='/console/' else '/assets/smart_helpdesk'+route
            for relative in sorted(paths):
                expected=(ROOT/folder/relative).read_bytes()
                asset=session.get(base+prefix+relative,timeout=30)
                if asset.status_code!=200 or hashlib.sha256(asset.content).digest()!=hashlib.sha256(expected).digest():
                    raise AssertionError('SERVED_ASSET_MISMATCH:'+relative)
                all_assets.append({'surface':route,'file':relative,'sha256':hashlib.sha256(expected).hexdigest()})
        (e.root/'served-assets.json').write_text(json.dumps(all_assets,indent=2)+'\n')
        e.check('FP03-all-built-assets-served',bool(all_assets),'Every emitted entry/chunk/CSS matches bytes served over HTTPS',{'assets':len(all_assets),'artifact':'served-assets.json'})
        account=ais['accounts']['manager'];source=client.session(account['email'],base=ais['url'],password=account['password'])
        foreign=client.session();foreign.cookies.set('sid',source.cookies.get('sid'))
        response=foreign.get(bms['url']+'/api/method/frappe.auth.get_logged_user',timeout=30)
        e.check('FP04-AIS-BMS-session-separation',response.status_code in (401,403),'AIS session cannot authenticate on BMS database',{'http':response.status_code})
    except Exception as exc:
        error=exc
        import traceback
        (root/'operator/final-hardening-smoke-failure-private.txt').write_text(traceback.format_exc())
    finally:
        client.close()
        e.finish('final_hardening_smoke.py --runtime <owned-demo> --evidence <external-run>',error,
                 ['Real HTTPS/native only; no browser rendering, keyboard, screenshots or final security signoff'])
    sys.exit(1 if error else 0)
