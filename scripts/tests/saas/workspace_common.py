"""Owned P4 test helpers; credentials and operator diagnostics stay private."""
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from portal_client import PortalClient, REPO
from portal_browser_tools import PortalBrowser
from types import SimpleNamespace
from workspace_manifest import manifest

class WorkspaceClient(PortalClient):
    def fixtures(self):
        value=json.loads((self.root/'operator/p4-fixtures.json').read_text())
        if value.get('owner')!='P4-operations-technician':raise RuntimeError('P4 ownership required')
        return value
    def tenant_session(self,t,persona):
        a=t['accounts'][persona];s=self.session(a['email'],base=t['url'],password=a['password'])
        r=s.get(t['url']+'/api/method/smart_helpdesk.staff_workspace.bootstrap',timeout=30)
        if r.status_code!=200:raise RuntimeError('BOOTSTRAP_HTTP_'+str(r.status_code))
        s.headers['X-Frappe-CSRF-Token']=r.json()['message']['data']['csrf_token'];s.headers['Origin']=t['url'];return s
    def read(self,s,t,method,payload=None):
        r=s.post(t['url']+'/api/method/smart_helpdesk.staff_workspace.'+method,json=payload or {},timeout=45)
        try:b=r.json()
        except ValueError:b={}
        return r,b.get('message'),b.get('exc_type')
    def operator(self,action,payload):
        import sys
        result=subprocess.run([sys.executable,str(REPO/'scripts/tests/saas/workspace_operator.py'),action,'--runtime',str(self.root)],input=json.dumps(payload).encode(),capture_output=True,timeout=60)
        if result.returncode:
            (self.root/'operator/p4-operator-failure-private.txt').write_bytes(result.stdout+result.stderr)
            raise RuntimeError('P4_OPERATOR_FAILED:'+action)
        return json.loads(result.stdout)

class Evidence:
    def __init__(self,path,tasks,layer,environment):
        self.root=Path(path);self.root.mkdir(parents=True,exist_ok=False)
        manifest(self.root,'start')
        self.data={'run_id':self.root.name,'started_at':datetime.now(timezone.utc).isoformat(),'task_ids':tasks,'code_ref':{'sha':subprocess.check_output(['git','-c','safe.directory='+str(REPO),'rev-parse','HEAD'],cwd=REPO,text=True).strip(),'branch':subprocess.check_output(['git','-c','safe.directory='+str(REPO),'branch','--show-current'],cwd=REPO,text=True).strip(),'dirty':True,'artifact':'source-manifest-start.json'},'layer':layer,'environment':environment,'commands':[],'results':[],'limitations':[]}
    def check(self,name,condition,expected,actual):
        self.data['results'].append({'test_id':name,'status':'PASS' if condition else 'FAIL','expected':expected,'actual':actual});print(name,self.data['results'][-1]['status'],flush=True)
        self.save()
        if not condition:raise AssertionError(name)
    def save(self):
        self.data['finished_at']=datetime.now(timezone.utc).isoformat();self.data['overall_status']='FAIL' if any(x['status']!='PASS' for x in self.data['results']) else 'PASS'
        (self.root/'result.json').write_text(json.dumps(self.data,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    def finish(self,command,error=None,limitations=None):
        if error:self.data['results'].append({'test_id':'runner','status':'FAIL','expected':'Complete owned test','actual':type(error).__name__+':'+str(error)[:140]})
        self.data['limitations']=limitations or [];self.data['commands']=[{'command':command,'exit_code':int(any(x['status']!='PASS' for x in self.data['results']))}]
        manifest(self.root,'end');self.save()
