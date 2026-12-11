"""New P3-owned Pending canary proves bootstrap native monetary profile, no seed."""
import argparse
import json
import os
import uuid
from datetime import datetime,timezone
from pathlib import Path
from platform_client import PlatformClient
p=argparse.ArgumentParser();p.add_argument("--runtime",required=True);p.add_argument("--evidence",type=Path,required=True);args=p.parse_args();c=PlatformClient(args.runtime)
args.evidence.mkdir(parents=True,exist_ok=False);started=datetime.now(timezone.utc).isoformat();rows=[]
def check(test,yes,actual):
    rows.append({"test_id":test,"status":"PASS" if yes else "FAIL","expected":test,"actual":actual});print(test,rows[-1]["status"],flush=True)
    if not yes:raise AssertionError(test)
try:
    owner,admin=c.session("owner"),c.session("admin");_,boot,_=c.rpc(owner,"bootstrap");slug="p3-profile-"+uuid.uuid4().hex[:6]
    status,d,e=c.rpc(owner,"request_tenant",{"payload":{"slug":slug,"display_name":"P3 Profile Canary Synthetic","region":boot["region"],"profile":boot["profile"]},"idempotency_key":str(uuid.uuid4())},True)
    check("P3-profile-register",status==201,{"http":status,"error":e})
    canary={"owner":"P3-customer-portal","tenant_id":d["tenant_id"],"slug":slug}
    private=c.root/("operator/p3-profile-canary-"+slug+".json")
    private.write_text(json.dumps(canary,indent=2))
    status,d,e=c.action(admin,canary["tenant_id"],"confirm");check("P3-profile-confirm",status==202,{"http":status})
    outcome=c.wait(admin,d["operation_id"]);check("P3-profile-fresh-bootstrap",outcome["status"]=="Succeeded",outcome)
    tenant=c.tenant(admin,canary["tenant_id"]);check("P3-profile-Pending-unpublished",tenant["lifecycle"]=="Ready" and tenant["license_state"]=="Pending" and not tenant["site_url"],{"lifecycle":tenant["lifecycle"],"license":tenant["license_state"]})
    resource=next(json.loads(f.read_text()) for f in (c.root/"broker/resources").glob("*.json") if json.loads(f.read_text()).get("tenant_id")==canary["tenant_id"] and json.loads(f.read_text()).get("site_key"))
    canary["site_key"]=resource["site_key"];private.write_text(json.dumps(canary,indent=2))
    import frappe
    os.chdir(c.root/"data/sites");frappe.init(canary["site_key"],sites_path=".");frappe.connect()
    from smart_helpdesk.commercial import money_profile
    profile=money_profile("VND");counts={dt:frappe.db.count(dt) for dt in ("Customer","SHD Equipment","SHD Request","SHD Estimate","Sales Invoice")}
    check("P3-profile-native-precision",[profile[k] for k in ("amount_precision","rate_precision","quantity_precision")]==[0,6,6],profile)
    check("P3-profile-native-currency-display-default",frappe.db.get_default("currency")=="VND",{"currency":frappe.db.get_default("currency")})
    check("P3-profile-no-business-seed",not any(counts.values()),counts);frappe.destroy()
    url="https://"+canary["site_key"]+":"+str(c.marker["data_port"]);guest=c.session()
    for path in ("/portal/","/portal/requests/x","/api/method/smart_helpdesk.portal_workspace.bootstrap","/private/files/x.txt"):
        r=guest.get(url+path,timeout=20);check("P3-profile-Pending-denies-"+path,r.status_code in (403,421),{"http":r.status_code})
except Exception as e:rows.append({"test_id":"runner","status":"FAIL","actual":type(e).__name__+":"+str(e)[:160]})
finally:
    c.close();failed=any(r["status"]=="FAIL" for r in rows);(args.evidence/"result.json").write_text(json.dumps({"run_id":args.evidence.name,"started_at":started,"finished_at":datetime.now(timezone.utc).isoformat(),"task_ids":["P3-bootstrap-regression","P2-admission"],"code_ref":{"sha":"ba8bc7c","branch":"saas","dirty":True,"artifact":"P3 closeout manifest"},"layer":"native/HTTP","environment":{"pool":"dec09a owned new P3 canary"},"commands":[{"command":"portal_profile_canary.py","exit_code":int(failed)}],"results":rows,"limitations":["Canary intentionally stays Ready/Pending, no production migration"],"overall_status":"FAIL" if failed else "PASS"},ensure_ascii=False,indent=2)+"\n")
raise SystemExit(int(failed))
