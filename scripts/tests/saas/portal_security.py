"""P3 native revocation/stale/session/admission and legacy continuity gates."""
import argparse
import hashlib
import json
import time
from datetime import datetime,timedelta,timezone
from pathlib import Path
from portal_client import PortalClient

p=argparse.ArgumentParser();p.add_argument("--runtime",required=True);p.add_argument("--evidence",type=Path,required=True);args=p.parse_args();args.evidence.mkdir(parents=True,exist_ok=False)
c=PortalClient(args.runtime);started=datetime.now(timezone.utc).isoformat();rows=[];admin=None;restore=[]
def check(test,passed,actual):
    rows.append({"test_id":test,"status":"PASS" if passed else "FAIL","expected":test,"actual":actual});print(test,rows[-1]["status"],flush=True)
    if not passed:raise AssertionError(test)
def action(t,kind,**extra):
    code,d,e=c.action(admin,t["tenant_id"],kind,**extra)
    if code!=202:raise RuntimeError("LIFECYCLE_"+kind+":"+str(e))
    outcome=c.wait(admin,d["operation_id"],timeout=180)
    if outcome["status"]!="Succeeded":raise RuntimeError("LIFECYCLE_FAILED:"+kind)
def bootstrap(s,t):
    r=s.get(t["url"]+"/api/method/smart_helpdesk.portal_workspace.bootstrap",timeout=30)
    return r,r.json().get("message",{}).get("data",{}) if r.headers.get("Content-Type","").startswith("application/json") else {}
try:
    for t in c.fixtures()["tenants"]:
        if "revokable" not in t["accounts"]:c.operator("revokable-persona",{"tenant":t["key"]})
    fixtures=c.fixtures();admin=c.session("admin")
    for t in fixtures["tenants"]:
        key=t["key"];a=t["scopes"][0];staff=c.tenant_session(t,"staff");customer=c.tenant_session(t,"approver");revokable=c.tenant_session(t,"revokable")
        for endpoint in ("requests","equipment_list","dashboard"):
            r,d,e=c.read(customer,t,endpoint);check(key+"-final-projection-"+endpoint,r.status_code==200,{"http":r.status_code,"category":e})
        request,payload,intake_key=c.intake(revokable,t,a,"P3 revoke and stale fixture "+key)
        c.apply(staff,t,"triage",request=request,priority="Medium",reason="P3 scoped security fixture",owner=t["accounts"]["staff"]["email"],agreement=a["agreement"])
        record=staff.get(t["url"]+"/api/resource/SHD Request/"+request,timeout=30).json()["data"]
        wo=c.apply(staff,t,"create_work_order",origin_kind="INCIDENT",origin=record["incident"],scope_text="P3 security bounded work package",package_key="MAIN")["name"]
        expiry=(datetime.now(timezone.utc)+timedelta(days=1)).isoformat()
        old=c.apply(staff,t,"propose_estimate",work_order_id=wo,lines=[{"item":"P3-SERVICE","quantity":"1","rate":"150000"}],currency="VND",expires_at=expiry)
        _,d,_=c.read(revokable,t,"request_detail",{"request":request});quote=d["data"]["estimates"][0];check(key+"-authority-positive-before-revoke",quote["can_decide"],{"request":request,"estimate":old["name"]})
        new=c.apply(staff,t,"propose_estimate",work_order_id=wo,lines=[{"item":"P3-SERVICE","quantity":"1","rate":"160000"}],currency="VND",expires_at=expiry)
        decision={"estimate":quote["source"]["name"],"binding_hash":quote["binding_hash"],"approve":True,"reason":"P3 stale document test"}
        r,_,e=c.command(revokable,t,"decide_estimate",decision);check(key+"-stale-version-denied",r.status_code in (400,417),{"http":r.status_code,"category":e})
        _,events,_=c.read(customer,t,"timeline",{"request":request,"limit":50});check(key+"-timeline-real-supersession",any(x["event_type"]=="EstimateSuperseded" and x["aggregate_id"]==old["name"] for x in events["data"]["items"]),{"event_types":[x["event_type"] for x in events["data"]["items"]]})
        event_id=events["data"]["items"][0]["name"];r=customer.get(t["url"]+"/api/resource/SHD Event/"+event_id,timeout=30);check(key+"-raw-internal-event-denied",r.status_code==403,{"http":r.status_code})
        _,d,_=c.read(revokable,t,"request_detail",{"request":request});quote=d["data"]["estimates"][0];reject={"estimate":quote["source"]["name"],"binding_hash":quote["binding_hash"],"approve":False,"reason":"P3 customer requests revised scope"}
        r,result,e=c.command(revokable,t,"decide_estimate",reject);check(key+"-reject-real-positive",r.status_code==200 and result["status"]=="Rejected",{"http":r.status_code,"category":e})
        c.operator("customer-role",{"tenant":key,"persona":"revokable","enabled":False})
        r,d=bootstrap(revokable,t);check(key+"-role-revoked-bootstrap",r.status_code==200 and not d["can_access"],{"http":r.status_code,"capability":d.get("can_access")})
        r,_,e=c.read(revokable,t,"requests");check(key+"-role-revoked-direct-query",r.status_code==403,{"http":r.status_code})
        c.operator("customer-role",{"tenant":key,"persona":"revokable","enabled":True})
        revokable=c.tenant_session(t,"revokable");_,d=bootstrap(revokable,t);check(key+"-role-native-restored",d["can_access"],{})
        next_quote=c.apply(staff,t,"propose_estimate",work_order_id=wo,lines=[{"item":"P3-SERVICE","quantity":"1","rate":"170000"}],currency="VND",expires_at=expiry)
        _,d,_=c.read(revokable,t,"request_detail",{"request":request});quote=d["data"]["estimates"][0]
        c.operator("authority",{"tenant":key,"scope":"A","persona":"revokable"})
        r,_,e=c.command(revokable,t,"decide_estimate",{"estimate":quote["source"]["name"],"binding_hash":quote["binding_hash"],"approve":True,"reason":"P3 revoked authority test"});check(key+"-authority-revoked-between-read-write",r.status_code==403,{"http":r.status_code})
        _,d,_=c.read(revokable,t,"request_detail",{"request":request});check(key+"-capability-withdrawn",not d["data"]["estimates"][0]["can_decide"],{})
        r=customer.post(t["url"]+"/api/method/smart_helpdesk.service_queries.upload_evidence",json={"attached_to_doctype":"SHD Work Order","attached_to_name":wo,"file_name":"probe.txt","content_base64":"UDM="},timeout=30);check(key+"-customer-staff-evidence-upload-denied",r.status_code==403,{"http":r.status_code})
        r=customer.post(t["url"]+"/api/resource/SHD Request",json={"company":t["company"],"customer":a["customer"],"subject":"P3 generic bypass"},timeout=30);check(key+"-native-generic-write-denied",r.status_code in (403,417),{"http":r.status_code})
        r=customer.post(t["url"]+"/api/method/upload_file",files={"file":("p3-forged.txt",b"P3 forged attachment")},data={"doctype":"SHD Request","docname":t["scopes"][1]["requests"][0],"is_private":"1"},timeout=30);check(key+"-forged-upload-denied",r.status_code in (403,417),{"http":r.status_code})
        c.operator("grant",{"tenant":key,"scope":"A","persona":"revokable","kind":"revoke"})
        for method,pay in (("request_detail",{"request":request}),("timeline",{"request":request}),("files",{"request":a["requests"][0]}),("equipment_detail",{"equipment":a["equipment"]}),("command_outcome",{"command":"receive_request","idempotency_key":intake_key})):
            r,_,e=c.read(revokable,t,method,pay);check(key+"-revoked-grant-"+method,r.status_code==403,{"http":r.status_code})
        r,_,e=c.command(revokable,t,"receive_request",payload,intake_key);check(key+"-revoked-grant-replay-denied",r.status_code==403,{"http":r.status_code})
        r=revokable.get(t["url"]+a["file"]["url"],timeout=30);check(key+"-revoked-grant-file-denied",r.status_code in (403,404),{"http":r.status_code})
        viewer=c.tenant_session(t,"viewer");c.operator("session",{"tenant":key,"persona":"viewer"});r,d=bootstrap(viewer,t);check(key+"-expired-native-session",r.status_code==200 and not d["user"],{"http":r.status_code})
        r,_,_=c.read(viewer,t,"requests");check(key+"-expired-session-direct-query",r.status_code in (401,403),{"http":r.status_code})
        viewer=c.tenant_session(t,"viewer");r=viewer.post(t["url"]+"/api/method/logout",json={},timeout=30);r,d=bootstrap(viewer,t);check(key+"-logout-native-session",r.status_code==200 and not d["user"],{"http":r.status_code})
        customer=c.tenant_session(t,"approver");c.operator("flag",{"tenant":key,"enabled":False});restore.append(t)
        r=customer.get(t["url"]+"/portal/",timeout=30);check(key+"-rollout-off-route",r.status_code==404,{"http":r.status_code})
        r=customer.get(t["url"]+"/shd_portal",timeout=30);check(key+"-legacy-rollback-available",r.status_code==200 and "customer_portal.js" in r.text,{"http":r.status_code})
        c.operator("flag",{"tenant":key,"enabled":True});restore.remove(t)
        r=staff.get(t["url"]+"/desk",timeout=30);check(key+"-Desk-continuity",r.status_code==200,{"http":r.status_code})
        r=staff.get(t["url"]+"/shd_work",timeout=30);check(key+"-technician-legacy-continuity",r.status_code==200,{"http":r.status_code})
    # Lifecycle only on owned P3 beta; original P2 demo tenants are untouched.
    alpha,beta=fixtures["tenants"];beta_session=c.tenant_session(beta,"approver");alpha_session=c.tenant_session(alpha,"approver")
    action(beta,"suspend")
    for path in ("/portal/","/portal/requests/"+beta["scopes"][0]["requests"][0],"/api/method/smart_helpdesk.portal_workspace.bootstrap",beta["scopes"][0]["file"]["url"]):
        r=beta_session.get(beta["url"]+path,timeout=20);check("P3-suspended-denied-"+path,r.status_code==403,{"http":r.status_code})
    r=alpha_session.get(alpha["url"]+"/portal/",timeout=20);check("P3-suspend-other-tenant-continuity",r.status_code==200,{"http":r.status_code})
    action(beta,"resume");r,d=bootstrap(beta_session,beta);check("P3-resume-old-session-revoked",r.status_code==200 and not d["user"],{"http":r.status_code})
    beta_session=c.tenant_session(beta,"approver");until=(datetime.now(timezone.utc)+timedelta(seconds=30)).isoformat();action(beta,"renew",valid_until=until,reference="P3 local expiry drill, no commercial payment")
    while datetime.now(timezone.utc)<datetime.fromisoformat(until):time.sleep(.5)
    for path in ("/portal/","/api/method/smart_helpdesk.portal_workspace.bootstrap",beta["scopes"][0]["file"]["url"]):
        r=beta_session.get(beta["url"]+path,timeout=20);check("P3-expired-denied-"+path,r.status_code==403,{"http":r.status_code})
    for _ in range(45):
        current=c.tenant(admin,beta["tenant_id"])
        if current["lifecycle"]=="Suspended":break
        time.sleep(1)
    check("P3-expiry-reconciled",current["lifecycle"]=="Suspended" and current["license_state"]=="Expired",{"lifecycle":current["lifecycle"],"license":current["license_state"]})
    action(beta,"resume",valid_until=(datetime.now(timezone.utc)+timedelta(days=20)).isoformat(),reference="Restore owned P3 synthetic license after expiry drill")
    for name in ("dong-tam-8a17337","dong-tam-9499ce7"):
        base="https://"+name+"."+c.marker["domain_suffix"]+":"+str(c.marker["data_port"]);r=c.session().get(base+"/portal/",timeout=20);check("P3-quarantine-archived-denies-"+name,r.status_code in (403,421),{"http":r.status_code})
    r=admin.get(c.base+"/console/",timeout=20);check("P3-P2-console-continuity",r.status_code==200 and "type=\"module\"" in r.text,{"http":r.status_code})
except Exception as e:rows.append({"test_id":"runner","status":"FAIL","actual":type(e).__name__+":"+str(e)[:160]})
finally:
    for t in restore:
        try:c.operator("flag",{"tenant":t["key"],"enabled":True})
        except Exception:rows.append({"test_id":"restore-flag","status":"FAIL","actual":"Operator recovery required"})
    c.close();failed=any(r["status"]=="FAIL" for r in rows)
    (args.evidence/"result.json").write_text(json.dumps({"run_id":args.evidence.name,"started_at":started,"finished_at":datetime.now(timezone.utc).isoformat(),"task_ids":["P3-T3","P2-admission-regression","R-SEC"],"code_ref":{"sha":"ba8bc7c","branch":"saas","dirty":True,"artifact":"P3 closeout source manifest"},"layer":"native/HTTPS","environment":{"runtime":"P3 owned sites, dec09a"},"commands":[{"command":"portal_security.py","exit_code":int(failed)}],"results":rows,"limitations":["Dedicated revokable users retain revoked audit history; no user demo tenants modified; expiry is synthetic license metadata, not a payment assertion"],"overall_status":"FAIL" if failed else "PASS"},ensure_ascii=False,indent=2)+"\n")
raise SystemExit(int(failed))
