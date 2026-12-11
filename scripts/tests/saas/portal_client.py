"""Real tenant HTTPS helper. No account proxy or response/permission mocks."""
import json
import subprocess
import sys
import uuid
from pathlib import Path
from platform_client import PlatformClient
REPO=Path(__file__).resolve().parents[3]

class PortalClient(PlatformClient):
    def fixtures(self):return json.loads((self.root/"operator/p3-fixtures.json").read_text())
    def tenant_session(self,t,persona):
        a=t["accounts"][persona];s=self.session(a["email"],base=t["url"],password=a["password"])
        r=s.get(t["url"]+"/api/method/smart_helpdesk.portal_workspace.bootstrap",timeout=30)
        if r.status_code!=200:raise RuntimeError("BOOTSTRAP_HTTP_"+str(r.status_code))
        s.headers["X-Frappe-CSRF-Token"]=r.json()["message"]["data"]["csrf_token"];s.headers["Origin"]=t["url"]
        return s
    def read(self,s,t,method,payload=None):
        r=s.post(t["url"]+"/api/method/smart_helpdesk.portal_workspace."+method,json=payload or {},timeout=30)
        try:b=r.json()
        except ValueError:b={}
        return r,b.get("message"),b.get("exc_type")
    def command(self,s,t,command,payload,key=None):
        r=s.post(t["url"]+"/api/method/smart_helpdesk.api.execute",json={"command":command,"payload":payload,"idempotency_key":key or str(uuid.uuid4())},timeout=40)
        try:b=r.json()
        except ValueError:b={}
        return r,b.get("message"),b.get("exc_type")
    def apply(self,s,t,command,**payload):
        r,d,e=self.command(s,t,command,payload)
        if r.status_code!=200:raise RuntimeError(command+":"+str(r.status_code)+":"+str(e))
        return d
    def intake(self,s,t,scope,subject):
        at=s.get(t["url"]+"/api/method/smart_helpdesk.portal_workspace.bootstrap",timeout=30).json()["message"]["observed_at"]
        payload={k:scope[k] for k in ("company","customer","site")}|{"equipment":scope["equipment"],"subject":subject,"reported_at":at,"received_at":at};key=str(uuid.uuid4())
        r,d,e=self.command(s,t,"receive_request",payload,key)
        if r.status_code!=200:raise RuntimeError("INTAKE_"+str(r.status_code)+":"+str(e))
        return d["name"],payload,key
    def operator(self,action,payload):
        result=subprocess.run([sys.executable,str(REPO/"scripts/tests/saas/portal_operator.py"),action,"--runtime",str(self.root)],input=json.dumps(payload).encode(),capture_output=True,timeout=50)
        if result.returncode:
            (self.root/"operator/p3-operator-failure-private.txt").write_bytes(result.stdout+result.stderr)
            raise RuntimeError("OPERATOR_FAILED:"+action)
        return json.loads(result.stdout)
