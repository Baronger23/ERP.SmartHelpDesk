"""Offline P5 validation; never starts, migrates or recreates a site."""
import argparse,json,os,subprocess,sys
from pathlib import Path
from datetime import datetime,timezone
from workspace_manifest import manifest
p=argparse.ArgumentParser();p.add_argument('--evidence',type=Path,required=True);a=p.parse_args()
a.evidence.mkdir(parents=True,exist_ok=False);manifest(a.evidence,'start');started=datetime.now(timezone.utc).isoformat();rows=[];commands=[]
npm='npm.cmd' if os.name=='nt' else 'npm'
for label,cmd in [('typecheck',[npm,'run','typecheck']),('frontend-tests',[npm,'test']),('production-build',[npm,'run','build']),('audit',[npm,'audit','--audit-level=high']),('python-compile',[sys.executable,'-m','compileall','-q','apps/shd_platform','infra/provisioning-executor','scripts/tests/saas'])]:
 r=subprocess.run(cmd,capture_output=True);log=label+'.txt';(a.evidence/log).write_bytes(r.stdout+r.stderr);commands.append({'command':' '.join(cmd),'exit_code':r.returncode,'log':log});rows.append({'test_id':label,'status':'PASS' if r.returncode==0 else 'FAIL','expected':'Exit 0','actual':{'exit_code':r.returncode,'log':log}});print(label,rows[-1]['status'],flush=True)
 if r.returncode:break
manifest(a.evidence,'end');failed=any(x['status']!='PASS' for x in rows)
(a.evidence/'result.json').write_text(json.dumps({'run_id':a.evidence.name,'started_at':started,'finished_at':datetime.now(timezone.utc).isoformat(),'task_ids':['P5-build'],'code_ref':{'sha':'ba8bc7c','branch':'saas','dirty':True,'artifact':'source-manifest-start.json'},'layer':'offline','environment':{'runtime':'npm workspace'},'commands':commands,'results':rows,'limitations':['Offline checks do not prove native DB, permissions or browser acceptance.'],'overall_status':'FAIL' if failed else 'PASS'},indent=2)+'\n');sys.exit(int(failed))
