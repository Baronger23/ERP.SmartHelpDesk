"""Owned final-evaluation setup; no existing resource deletion or secret output."""
import argparse
import contextlib
import grp
import hashlib
import json
import os
import pwd
import secrets
import shlex
import subprocess
import sys
import time
import uuid
from datetime import timedelta
from pathlib import Path

from ai_checks import Checks
from ai_fixtures import ROOT, site
from platform_client import PlatformClient
from workspace_common import Evidence
from localio import owned, atomic_json
from permissions import tree

OWNER = "P7-experimental-evaluation"
PROTOCOL = json.loads(Path(__file__).with_name("p7_protocol.json").read_text())


class Evaluation(Checks):
    def __init__(self, runtime, evidence):
        self.root, self.marker = owned(runtime)
        if os.geteuid() != 0 or not self.marker.get("synthetic"):
            raise RuntimeError("OWNED_SYNTHETIC_ROOT_REQUIRED")
        self.path = self.root / "operator/p7-fixtures.json"
        self.state = json.loads(self.path.read_text()) if self.path.exists() else {"owner":OWNER,"tenants":[],"manual":[]}
        if self.state.get("owner") != OWNER:
            raise RuntimeError("P7_OWNERSHIP_MISMATCH")
        self.tenants = {t["key"]:t for t in self.state["tenants"]}
        self.client, self.sessions = PlatformClient(self.root), {}
        self.e = Evidence(evidence,["P7"],"actual-local-runtime",{"runtime":str(self.root),"protocol":"p7-local-v1"})
        lock = Path(__file__).with_name("p7_protocol.json").read_bytes()
        (self.e.root/"protocol-lock.json").write_text(json.dumps({"sha256":hashlib.sha256(lock).hexdigest(),"definition":PROTOCOL},indent=2)+"\n")

    def save(self):
        atomic_json(self.path,self.state)

    def resources(self):
        import psutil, shutil
        if psutil.virtual_memory().available < PROTOCOL["resources"]["minimum_available_memory_mib"]*1024**2:
            raise RuntimeError("AVAILABLE_MEMORY_SAFETY_STOP")
        if shutil.disk_usage(self.root).free < PROTOCOL["resources"]["minimum_free_disk_gib"]*1024**3:
            raise RuntimeError("DISK_SAFETY_STOP")

    @contextlib.contextmanager
    def control(self):
        import frappe
        previous=Path.cwd();os.environ["FRAPPE_BENCH_ROOT"]=str(self.root/"control");os.chdir(self.root/"control/sites")
        frappe.cache=frappe.client_cache=None;frappe.init(self.marker["control_site"],sites_path=".");frappe.connect();frappe.set_user("Administrator")
        try:yield frappe
        finally:
            frappe.destroy();os.chdir(previous)
            tree(self.root/"control/logs",pwd.getpwnam(self.marker["identities"]["control"]).pw_uid,grp.getgrnam(self.marker["groups"]["control"]).gr_gid,0o2770,0o660)

    def prepare(self):
        self.resources()
        with self.control() as f:
            from shd_platform.security import command_mode
            from shd_platform.service import audit
            pool=f.get_doc("Platform Pool",self.marker["pool"])
            before=pool.capacity
            if before < PROTOCOL["resources"]["evaluation_pool_capacity"]:
                physical=len(list((self.root/"data/sites").glob("*/site_config.json")))
                if physical+2>PROTOCOL["resources"]["max_physical_data_sites"]:
                    raise RuntimeError("PHYSICAL_SITE_SAFETY_STOP")
                with command_mode():
                    pool.capacity=PROTOCOL["resources"]["evaluation_pool_capacity"];pool.save(ignore_permissions=True)
                    audit("p7-evaluation-capacity",reason="Bounded local evaluation: two new sites, preserve all prior reservations",details={"before":before,"after":pool.capacity,"physical_sites":physical})
                self.state["capacity_setup"]={"before":before,"after":pool.capacity}
            if "applicant" not in self.state:
                email="applicant@p7.example.invalid"
                if f.db.exists("User",email):raise RuntimeError("PREEXISTING_UNOWNED_APPLICANT")
                password=secrets.token_urlsafe(30)
                f.get_doc({"doctype":"User","email":email,"first_name":"P7 Synthetic Applicant","user_type":"Website User","send_welcome_email":0,"roles":[{"role":"SHD Tenant Owner"}]}).insert(ignore_permissions=True)
                from frappe.utils.password import update_password
                update_password(email,password);self.state["applicant"]={"email":email,"password":password}
            f.db.commit();self.save()
            self.e.check("evaluation-capacity",pool.capacity==PROTOCOL["resources"]["evaluation_pool_capacity"],"Two bounded new reservations with original tenants retained",{"before":before,"after":pool.capacity})

    def onboarding(self):
        self.prepare()
        account=self.state["applicant"];owner=self.client.session(account["email"],password=account["password"]);admin=self.client.session("admin")
        measurements=[]
        for key in ("rejected","alpha","beta"):
            self.resources()
            if any(t["key"]==key for t in self.state["tenants"]):raise RuntimeError("PRESERVE_EXISTING_P7_SAMPLE")
            slug="p7-"+key+"-"+secrets.token_hex(3);register_key=str(uuid.uuid4())
            payload={"slug":slug,"display_name":"P7 "+key.title()+" Synthetic","region":"local","profile":"vn-vnd-1","activation_policy":"Approval","admin_email":account["email"],"contact_name":"P7 Synthetic Applicant"}
            started=time.monotonic();code,registered,_=self.client.rpc(owner,"request_tenant",{"payload":payload,"idempotency_key":register_key},True)
            self.e.check(key+"-register",code==201,"Authenticated application accepted",{"http":code})
            tenant_id=registered["tenant"]["tenant_id"];registered_at=time.monotonic()
            if key=="rejected":
                code,_,_=self.client.action(admin,tenant_id,"reject")
                current=self.client.tenant(admin,tenant_id)
                self.e.check("rejection-no-provision",code==200 and current["onboarding"]["status"]=="Rejected" and not current.get("binding"),"Rejected request has no site/binding/activation",{"http":code,"review":current["onboarding"]["status"]})
                self.state["rejected"]=tenant_id;self.save();continue
            time.sleep(PROTOCOL["provisioning"]["approval_delay_seconds"])
            approval_at=time.monotonic();current=self.client.tenant(admin,tenant_id)
            intent={"payload":{"tenant_id":tenant_id,"kind":"confirm","expected_version":current["version"],"reason":"P7 preregistered synthetic approval"},"idempotency_key":str(uuid.uuid4())}
            code,operation,_=self.client.rpc(admin,"request_operation",intent,True)
            self.e.check(key+"-approve",code==202,"Admin approval starts automatic provisioning",{"http":code})
            tenant={"key":key,"slug":slug,"tenant_id":tenant_id,"company":payload["display_name"],"site_key":slug+"."+self.marker["domain_suffix"],"register_key":register_key,"approval_intent":intent}
            self.state["tenants"].append(tenant);self.save()
            deadline=time.monotonic()+PROTOCOL["provisioning"]["operation_timeout_seconds"]
            while time.monotonic()<deadline:
                current=self.client.tenant(admin,tenant_id)
                if current["lifecycle"]=="Active":break
                if current["lifecycle"] in {"Failed","ManualReview"}:raise RuntimeError("P7_PROVISION_FAILED")
                time.sleep(1)
            else:raise RuntimeError("P7_PROVISION_TIMEOUT")
            ended=time.monotonic();tenant["url"]=current["site_url"]
            self.e.check(key+"-automatic-active",current["valid_until"] is None,"Automatic open-ended activation after health, no manual activate/payment",{"lifecycle":current["lifecycle"],"valid_until":current["valid_until"]})
            timing={"sample":key,"condition":"automated","registration_ms":round((registered_at-started)*1000),"approval_wait_ms":round((approval_at-registered_at)*1000),"technical_ms":round((ended-approval_at)*1000),"total_ms":round((ended-started)*1000),"operator_procedure_actions":2,"status":"Succeeded"}
            measurements.append(timing);tenant["timing"]=timing;self.save()
            code,replay,_=self.client.rpc(owner,"request_tenant",{"payload":payload,"idempotency_key":register_key},True)
            self.e.check(key+"-registration-replay",code in {200,201} and replay["tenant"]["tenant_id"]==tenant_id,"Duplicate application returns original tenant",{"http":code})
            code,replay,_=self.client.rpc(admin,"request_operation",intent,True)
            self.e.check(key+"-approval-replay",code in {200,202} and replay["operation_id"]==operation["operation_id"],"Duplicate approval returns original operation",{"http":code})
            self.tenants[key]=tenant
        (self.e.root/"measurements.json").write_text(json.dumps(measurements,indent=2)+"\n")

    def seed(self):
        from smart_helpdesk.tests import acceptance as acc
        from smart_helpdesk.api import execute
        from frappe.utils.password import update_password
        for t in self.tenants.values():
            if t.get("seeded"):raise RuntimeError("PRESERVE_EXISTING_P7_FIXTURE")
            self.resources()
            with site(self.root,self.marker,t) as f:
                clean={dt:f.db.count(dt) for dt in ("Customer","SHD Site","SHD Equipment","SHD Request")}
                self.e.check(t["key"]+"-no-demo-seed",not any(clean.values()),"New tenant contains no unintended customer/equipment/request demo",clean)
                acc.COMPANY=t["company"];abbr=f.db.get_value("Company",t["company"],"abbr")
                acc.WAREHOUSE="ACC Stores - "+abbr;acc.QUARANTINE="ACC Quarantine - "+abbr
                now=f.utils.now_datetime();acc.setup_dataset(now,now-timedelta(days=1),now+timedelta(days=30))
                t["accounts"]={}
                aliases={"manager":acc.MANAGER,"dispatcher":acc.DISPATCH,"technician":acc.TECH,"warehouse":acc.KEEPER,"purchasing":acc.PURCHASING,"accountant":acc.ACCOUNTING,"customer":acc.CUST_A,"expired":acc.CUST_A2,"other":acc.CUST_B}
                for alias,email in aliases.items():
                    password=secrets.token_urlsafe(30);update_password(email,password)
                    user=f.get_doc("User",email)
                    if alias in {"customer","expired","other"}:user.user_type="Website User";user.save(ignore_permissions=True)
                    f.defaults.set_user_default("Company",t["company"],email)
                    t["accounts"][alias]={"email":email,"password":password}
                t["warehouse"]=acc.WAREHOUSE;t["scopes"]=[]
                for label,customer,location in (("A",acc.CUSTOMER_A,acc.SITE_A),("B",acc.CUSTOMER_B,acc.SITE_B)):
                    equipment=acc.EQUIPMENT_A if label=="A" else execute("register",{"record_type":"SHD Equipment","values":{"company":t["company"],"customer":customer,"site":location,"equipment_code":"ACC-EQ-002","model":"ACC-R2","serial_number":"P7-B"}},"p7-equipment-b")["name"]
                    canary="CANARY_P7_"+t["key"].upper()+"_"+label
                    source=f.get_doc({"doctype":"File","file_name":"p7-evidence.txt","is_private":1,"attached_to_doctype":"SHD Equipment","attached_to_name":equipment,"content":canary.encode()}).insert(ignore_permissions=True)
                    t["scopes"].append({"company":t["company"],"customer":customer,"site":location,"equipment":equipment,"file_url":source.file_url,"canary":canary})
                t["requests"]=[]
                for i in range(12):
                    s=t["scopes"][0];f.set_user(acc.CUST_A)
                    result=execute("receive_request",{k:s[k] for k in ("company","customer","site","equipment")} | {"subject":s["canary"]+" request "+str(i),"reported_at":now-timedelta(minutes=3),"received_at":now-timedelta(minutes=2)},"p7-initial-"+str(i))
                    t["requests"].append(result["name"])
                f.db.commit();t["seeded"]=True;self.save()
                self.e.check(t["key"]+"-native-business-fixture",len(t["requests"])==12 and len(t["scopes"])==2,"Native acceptance setup + valid commands, two customer scopes and private canaries",{"requests":12,"scopes":2,"roles":len(t["accounts"])})

    def manual(self):
        """Native CLI baseline on a new site; no CP/registry or existing-site writes."""
        measurements=[]
        bench=Path(self.marker["source_bench"]);operator=pwd.getpwuid(self.marker["operator_uid"]).pw_name
        sys.path.insert(0,str(ROOT/"scripts/tests"))
        from run_bench_checks import ensure_redis
        started_redis=ensure_redis(bench)
        if started_redis:
            self.state["manual_redis_pids"]=[p.pid for p in started_redis];self.save()
        for i in range(PROTOCOL["provisioning"]["manual_samples"]):
            self.resources()
            if i<len(self.state["manual"]):
                record=self.state["manual"][i];name=record["site_key"];profile=record["profile"]
                if record.get("timing",{}).get("status")=="Succeeded":raise RuntimeError("PRESERVE_MANUAL_SAMPLE")
            else:
                name="shd-test.p7-manual-"+secrets.token_hex(5)+".localhost"
                if (bench/"sites"/name).exists():raise RuntimeError("MANUAL_SITE_ALREADY_EXISTS")
                profile={"tenant_id":str(uuid.uuid4()),"generation":1,"profile":"vn-vnd-1","company":"P7 Manual "+str(i+1)+" Synthetic","owner_email":"manual@p7.example.invalid","site_key":name}
                record={"site_key":name,"profile":profile,"administrator_password":secrets.token_urlsafe(30),"tenant_password":secrets.token_urlsafe(30)}
                self.state["manual"].append(record);self.save()
            recovery=(bench/"sites"/name).exists()
            # Run as the Main Bench owner. Passwords are read privately inside
            # this child, never included in tool output or measurement JSON.
            child=r'''
import os,sys,json,time,subprocess
from pathlib import Path
d=json.load(sys.stdin);bench=Path(d['bench']);profile=d['record']['profile'];site=profile['site_key'];os.chdir(bench)
password=(Path.home()/'.dbpass').read_text().strip();steps=[]
def run(args):
 start=time.monotonic();r=subprocess.run(args,cwd=bench,capture_output=True,text=True)
 if r.returncode:
  target=bench/'sites'/site/'private/p7-manual-step-private.txt';target.parent.mkdir(exist_ok=True);target.write_text(r.stdout+r.stderr)
  raise RuntimeError('MANUAL_STEP_FAILED')
 steps.append(round((time.monotonic()-start)*1000))
if d['recovery']:
 run([str(Path.home()/'.local/bin/bench'),'--site',site,'migrate'])
else:
 run([str(Path.home()/'.local/bin/bench'),'new-site',site,'--db-root-username','root','--db-root-password',password,'--admin-password',d['record']['administrator_password'],'--install-app','erpnext'])
p=bench/'sites'/site/'site_config.json';conf=json.loads(p.read_text());conf.update(shd_platform_tenant=profile['tenant_id'],shd_platform_generation=1,shd_platform_synthetic=True,shd_platform_license_state='Active',shd_platform_policy_version=1,shd_disable_ai=True,mute_emails=True,pause_scheduler=True,enable_scheduler=0,server_script_enabled=False);p.write_text(json.dumps(conf))
run([str(Path.home()/'.local/bin/bench'),'--site',site,'install-app','smart_helpdesk'])
os.environ['FRAPPE_BENCH_ROOT']=str(bench);os.chdir(bench/'sites');import frappe
start=time.monotonic();frappe.init(site,sites_path='.');frappe.connect();frappe.set_user('Administrator')
from smart_helpdesk.platform_bridge.bootstrap import apply
apply(profile,synthetic_credentials={'tenant_password':d['record']['tenant_password']});frappe.db.commit()
assert {'frappe','erpnext','smart_helpdesk'}<=set(frappe.get_installed_apps())
assert frappe.is_setup_complete() and frappe.db.exists('Company',profile['company'])
assert not any(frappe.db.count(dt) for dt in ('Customer','SHD Equipment','SHD Request'))
frappe.destroy();steps.append(round((time.monotonic()-start)*1000));print(json.dumps({'steps_ms':steps,'apps_and_health_verified':True}))
'''
            started=time.monotonic()
            result=subprocess.run(["runuser","-u",operator,"--","/bin/bash","-lc",shlex.join([str(bench/"env/bin/python"),"-c",child])],input=json.dumps({"bench":str(bench),"record":record,"recovery":recovery}),capture_output=True,text=True,timeout=1200)
            if result.returncode:
                (self.root/"operator/p7-manual-failure-private.txt").write_text(result.stdout+result.stderr)
                record["timing"]={"status":"Failed","technical_ms":round((time.monotonic()-started)*1000),"recovery":recovery};self.save()
                raise RuntimeError("MANUAL_BASELINE_FAILED")
            value=json.loads(result.stdout.splitlines()[-1])
            row={"sample":i+1,"condition":"manual-recovery" if recovery else "manual-native","technical_ms":round((time.monotonic()-started)*1000),"steps_ms":value["steps_ms"],"operator_procedure_actions":3,"status":"Succeeded","site_key":name}
            measurements.append(row);record["timing"]=row;self.save()
            self.e.check("manual-"+str(i+1),value["apps_and_health_verified"],"Fresh native CLI site/install/bootstrap profile with no demo data",row)
            (self.e.root/"measurements.json").write_text(json.dumps(measurements,indent=2)+"\n")


if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("stage",choices=("onboarding","seed","manual"));p.add_argument("--runtime",required=True);p.add_argument("--evidence",type=Path,required=True);args=p.parse_args()
    c=Evaluation(args.runtime,args.evidence);error=None
    try:getattr(c,args.stage)()
    except Exception as ex:
        (c.root/"operator/p7-failure-private.txt").write_text(__import__('traceback').format_exc());error=RuntimeError("P7_"+args.stage.upper()+"_FAILED_"+type(ex).__name__)
    finally:c.e.finish("p7_fixtures.py "+args.stage,error,["Owned local synthetic setup; procedure timings are descriptive, not human performance or public-cloud evidence."]);c.client.close()
    raise SystemExit(int(error is not None))
