"""Reproducible offline P4 validation; never starts or recreates a site."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
from datetime import datetime, timezone
from workspace_browser import WorkspaceBrowser as PortalBrowser
from types import SimpleNamespace

p=argparse.ArgumentParser();p.add_argument('--evidence',type=Path,required=True);args=p.parse_args()
args.evidence.mkdir(parents=True,exist_ok=False)
started=datetime.now(timezone.utc).isoformat();rows=[];commands=[]
PortalBrowser.source_manifest(SimpleNamespace(root=args.evidence),'start')
npm='npm.cmd' if os.name=='nt' else 'npm'
for label,command in [('clean-install',[npm,'ci']),('typecheck',[npm,'run','typecheck']),('unit-contracts',[npm,'test']),('production-build',[npm,'run','build']),('dependency-audit',[npm,'audit','--audit-level=high'])]:
    result=subprocess.run(command,capture_output=True)
    log=label+'.txt';(args.evidence/log).write_bytes(result.stdout+result.stderr)
    commands.append({'command':' '.join(command),'exit_code':result.returncode,'log':log})
    rows.append({'test_id':label,'status':'PASS' if result.returncode==0 else 'FAIL','expected':'exit 0','actual':{'exit_code':result.returncode,'log':log}})
    print(label,rows[-1]['status'],flush=True)
    if result.returncode:break
PortalBrowser.source_manifest(SimpleNamespace(root=args.evidence),'end')
failed=any(r['status']=='FAIL' for r in rows)
(args.evidence/'result.json').write_text(json.dumps({'run_id':args.evidence.name,'started_at':started,'finished_at':datetime.now(timezone.utc).isoformat(),'task_ids':['P4-build'],'code_ref':{'sha':'ba8bc7c','branch':'saas','dirty':True,'artifact':'source-manifest-start.json'},'layer':'offline','environment':{'runtime':'Windows npm workspace'},'commands':commands,'results':rows,'limitations':['Transport unit tests use controlled fetch for error/epoch semantics; actual HTTPS DTO samples and separate native/browser runs supply runtime evidence. No lint configuration exists.'],'overall_status':'FAIL' if failed else 'PASS'},indent=2)+'\n')
sys.exit(int(failed))
