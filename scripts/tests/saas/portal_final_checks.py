"""Final real API projection bounds, expiry, rollout receipt and typed samples."""
import argparse
import json
import time
from datetime import datetime,timedelta,timezone
from pathlib import Path
from types import SimpleNamespace
from portal_client import PortalClient,REPO
from portal_browser_tools import PortalBrowser

p=argparse.ArgumentParser();p.add_argument("--runtime",required=True);p.add_argument("--evidence",type=Path,required=True);args=p.parse_args();args.evidence.mkdir(parents=True,exist_ok=False)
c=PortalClient(args.runtime);started=datetime.now(timezone.utc).isoformat();rows=[];flags=[]
def check(test,yes,actual):
    rows.append({"test_id":test,"status":"PASS" if yes else "FAIL","expected":test,"actual":actual});print(test,rows[-1]["status"],flush=True)
    if not yes:raise AssertionError(test)
def work(t,staff,scope,request):
    c.apply(staff,t,"triage",request=request,priority="Medium",reason="P3 final contract fixture",owner=t["accounts"]["staff"]["email"],agreement=scope["agreement"])
    record=staff.get(t["url"]+"/api/resource/SHD Request/"+request,timeout=30).json()["data"]
    return c.apply(staff,t,"create_work_order",origin_kind="INCIDENT",origin=record["incident"],scope_text="P3 final contract bounded package",package_key="MAIN")["name"]
try:
    PortalBrowser.source_manifest(SimpleNamespace(root=args.evidence),"start")
    alpha,beta=c.fixtures()["tenants"];staff=c.tenant_session(alpha,"staff");customer=c.tenant_session(alpha,"approver");other=c.tenant_session(alpha,"other");scope=alpha["scopes"][1]
    boot=customer.get(alpha["url"]+"/api/method/smart_helpdesk.portal_workspace.bootstrap",timeout=30).json()["message"]
    check("P3-subject-native-bound",boot["data"]["subject_max_length"]==140,{"max_length":boot["data"]["subject_max_length"],"native_metadata_evidence":"Data / varchar(140), read before this change"})
    at=boot["observed_at"];r,_,e=c.command(customer,alpha,"receive_request",{k:alpha["scopes"][0][k] for k in ("company","customer","site")}|{"equipment":alpha["scopes"][0]["equipment"],"subject":"X"*141,"reported_at":at,"received_at":at});check("P3-native-overlength-rejected",r.status_code in (400,417),{"http":r.status_code,"category":e})
    c.operator("limit-items",{"tenant":"alpha"});request,payload,key=c.intake(other,alpha,scope,"P3 bounded quote fixture (Customer B)");wo=work(alpha,staff,scope,request);lines=[{"item":f"P3-LIMIT-{i:03}","quantity":"1","rate":"1"} for i in range(201)];expiry=(datetime.now(timezone.utc)+timedelta(days=2)).isoformat()
    c.apply(staff,alpha,"propose_estimate",work_order_id=wo,lines=lines,currency="VND",expires_at=expiry)
    r,_,e=c.read(other,alpha,"request_detail",{"request":request});check("P3-oversize-quote-refused-whole",r.status_code in (400,417),{"http":r.status_code,"category":e,"quote_lines":201})
    c.apply(staff,alpha,"propose_estimate",work_order_id=wo,lines=lines[:200],currency="VND",expires_at=expiry)
    r,d,e=c.read(other,alpha,"request_detail",{"request":request});check("P3-exact-quote-bound-complete",r.status_code==200 and len(d["data"]["estimates"][0]["lines"])==200,{"http":r.status_code,"lines":len(d["data"]["estimates"][0]["lines"]) if d else None})
    c.operator("flag",{"tenant":"alpha","enabled":False});flags.append(alpha)
    r,d,e=c.read(other,alpha,"command_outcome",{"command":"receive_request","idempotency_key":key});check("P3-rollback-receipt-reader-retained",r.status_code==200 and d["data"]["result"]["name"]==request,{"http":r.status_code,"status":d["data"]["status"] if d else None})
    account=alpha["accounts"]["approver"];s=c.session();r=s.post(alpha["url"]+"/api/method/login",data={"usr":account["email"],"pwd":account["password"]},timeout=30);check("P3-legacy-native-landing",r.status_code==200 and r.json().get("home_page")=="shd_portal",{"http":r.status_code,"home_page":r.json().get("home_page")})
    c.operator("flag",{"tenant":"alpha","enabled":True});flags.remove(alpha)
    s=c.session();r=s.post(alpha["url"]+"/api/method/login",data={"usr":account["email"],"pwd":account["password"]},timeout=30);check("P3-react-native-landing",r.status_code==200 and r.json().get("home_page")=="portal",{"http":r.status_code,"home_page":r.json().get("home_page")})
    customer=c.tenant_session(alpha,"approver");staff=c.tenant_session(alpha,"staff");a=alpha["scopes"][0]
    expired_req,_,_=c.intake(customer,alpha,a,"P3 business quote expiry fixture");expired_wo=work(alpha,staff,a,expired_req)
    expires=(datetime.now(timezone.utc)+timedelta(seconds=6)).isoformat();c.apply(staff,alpha,"propose_estimate",work_order_id=expired_wo,lines=[{"item":"P3-SERVICE","quantity":"1","rate":"1"}],currency="VND",expires_at=expires)
    _,d,_=c.read(customer,alpha,"request_detail",{"request":expired_req});quote=d["data"]["estimates"][0];check("P3-quote-before-expiry-actionable",quote["can_decide"],{})
    _,before,_=c.read(customer,alpha,"dashboard")
    while datetime.now(timezone.utc)<=datetime.fromisoformat(expires):time.sleep(.2)
    _,d,_=c.read(customer,alpha,"request_detail",{"request":expired_req});_,after,_=c.read(customer,alpha,"dashboard")
    check("P3-expired-quote-not-actionable",not d["data"]["estimates"][0]["can_decide"],{})
    check("P3-dashboard-excludes-expired-quote",before["data"]["awaiting_estimates"]==after["data"]["awaiting_estimates"]+1,{"before":before["data"]["awaiting_estimates"],"after":after["data"]["awaiting_estimates"]})
    r,_,e=c.command(customer,alpha,"decide_estimate",{"estimate":quote["source"]["name"],"binding_hash":quote["binding_hash"],"approve":True,"reason":"P3 expired quote cannot be approved"});check("P3-expired-quote-command-denied",r.status_code in (400,417),{"http":r.status_code,"category":e})
    # Actual DTO samples for offline schema/transport checks; CSRF is explicitly replaced.
    samples={};fresh=customer.get(alpha["url"]+"/api/method/smart_helpdesk.portal_workspace.bootstrap",timeout=30).json()["message"];fresh["data"]["csrf_token"]="fixture-redacted";samples["bootstrap"]=fresh
    for method,pay in (("dashboard",{}),("requests",{"offset":0,"limit":20}),("catalog",{"kind":"sites"}),("equipment_list",{}),("equipment_detail",{"equipment":a["equipment"]}),("request_detail",{"request":a["requests"][1]}),("timeline",{"request":a["requests"][1]}),("files",{"request":a["requests"][0]})):
        r,d,e=c.read(customer,alpha,method,pay);check("P3-final-contract-"+method,r.status_code==200,{"http":r.status_code,"category":e});samples[method]=d
    (args.evidence/"dto-samples.json").write_text(json.dumps(samples,ensure_ascii=False,indent=2)+"\n")
    (args.evidence/"fixtures.json").write_text(json.dumps({"bounded_request":request,"bounded_work_order":wo,"quote_limit":200,"expired_quote_request":expired_req},indent=2)+"\n")
except Exception as e:rows.append({"test_id":"runner","status":"FAIL","actual":type(e).__name__+":"+str(e)[:160]})
finally:
    for t in flags:
        try:c.operator("flag",{"tenant":t["key"],"enabled":True})
        except Exception:rows.append({"test_id":"restore-flag","status":"FAIL","actual":"Owned operator recovery required"})
    c.close();failed=any(r["status"]=="FAIL" for r in rows)
    PortalBrowser.source_manifest(SimpleNamespace(root=args.evidence),"end")
    (args.evidence/"result.json").write_text(json.dumps({"run_id":args.evidence.name,"started_at":started,"finished_at":datetime.now(timezone.utc).isoformat(),"task_ids":["P3-contract","P3-rollback","P3-bounds"],"code_ref":{"sha":"ba8bc7c","branch":"saas","dirty":True,"artifact":"source-manifest-start.json"},"layer":"native/HTTPS","environment":{"runtime":"P3 owned alpha/beta, dec09a"},"commands":[{"command":"portal_final_checks.py","exit_code":int(failed)}],"results":rows,"limitations":["All fixture writes use native master setup and existing commands; no production schema change; DTO samples contain only owned synthetic data with CSRF replaced"],"overall_status":"FAIL" if failed else "PASS"},ensure_ascii=False,indent=2)+"\n")
raise SystemExit(int(failed))
