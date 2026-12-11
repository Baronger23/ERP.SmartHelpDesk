"""Fingerprint real demo business records before/after an idempotent seed replay."""
import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path

ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/'scripts/demo'))
from saas import load,database,preflight,verify
from workspace_common import Evidence


def snapshot(root,marker,state):
    result={}
    for tenant in state['tenants']:
        with database(root,marker,'data',tenant['site_key']) as f:
            from smart_helpdesk.schema import SCHEMAS
            tables=[*SCHEMAS,'Customer','Item','Warehouse','Stock Entry','Stock Entry Detail','Stock Ledger Entry','Bin',
                    'Purchase Order','Purchase Order Item','Purchase Receipt','Purchase Receipt Item',
                    'Sales Invoice','Sales Invoice Item','Payment Entry','Payment Entry Reference','GL Entry','Payment Ledger Entry']
            values={dt:f.get_all(dt,fields=['*'],order_by='name',limit_page_length=0) for dt in tables}
            passwords=f.db.sql('SELECT name,password FROM `__Auth` WHERE doctype=%s ORDER BY name','User')
            result[tenant['key']]={
                'business_sha256':hashlib.sha256(json.dumps(values,default=str,sort_keys=True).encode()).hexdigest(),
                'passwords_sha256':hashlib.sha256(json.dumps(passwords,default=str).encode()).hexdigest(),
                'manifest_sha256':hashlib.sha256(f.db.get_default('shd_showcase_manifest_v1').encode()).hexdigest(),
                'counts':{dt:len(rows) for dt,rows in values.items()}}
    return result


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--runtime',type=Path,required=True);p.add_argument('--evidence',type=Path,required=True);a=p.parse_args()
    root,marker,_,state=load(a.runtime)
    e=Evidence(a.evidence,['FP04'],'native/http',{'runtime':str(root),'synthetic':True})
    error=None
    try:
        preflight(root,marker,state)
        before=snapshot(root,marker,state)
        proc=subprocess.run([sys.executable,str(ROOT/'scripts/demo/saas.py'),'seed','--runtime',str(root)],capture_output=True,timeout=240)
        (e.root/'seed-replay.log').write_bytes(proc.stdout)
        if proc.returncode:
            raise RuntimeError('SEED_REPLAY_FAILED_SEE_PRIVATE_OPERATOR_DIAGNOSTICS')
        after=snapshot(root,marker,state)
        (e.root/'integrity.json').write_text(json.dumps({'before':before,'after':after},indent=2)+'\n')
        e.check('FP04-idempotent-ledgers-passwords',before==after,'Seed replay leaves all three existing demo tenants, native ledgers, manifests and passwords identical',{'identical':before==after,'tenants':list(after)})
        with database(root,marker,'data','ais.smarthelpdesk.localhost') as f:
            from smart_helpdesk.saas_demo import preflight as check
            try:
                check('bms')
            except ValueError:
                denied=True
            else:
                denied=False
            e.check('FP04-wrong-profile-denied',denied,'Seed refuses the wrong tenant/profile before writes',{'denied':denied})
        verify(root,marker,state)
        (e.root/'native-https.json').write_bytes((root/'operator/showcase-verification.json').read_bytes())
        e.check('FP04-current-reconciliation',True,'Current native stock/GL/SI/PE and named-role HTTPS reads reconcile',{'artifact':'native-https.json'})
    except Exception as exc:
        error=exc
        import traceback
        (root/'operator/showcase-checks-failure-private.txt').write_text(traceback.format_exc())
    finally:
        e.finish('showcase_checks.py --runtime <owned-demo> --evidence <external-run>',error,['Native/HTTPS only; browser and final acceptance remain open'])
    sys.exit(1 if error else 0)
