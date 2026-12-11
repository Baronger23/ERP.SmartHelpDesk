"""Real HTTPS P3 two-tenant/customer isolation and command regression."""
import argparse
import concurrent.futures
import hashlib
import json
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from platform_client import PlatformClient

p=argparse.ArgumentParser();p.add_argument("--runtime",type=Path,required=True);p.add_argument("--evidence",type=Path,required=True);args=p.parse_args()
args.evidence.mkdir(parents=True,exist_ok=False);c=PlatformClient(args.runtime);state=json.loads((args.runtime/"operator/p3-fixtures.json").read_text());rows=[];started=datetime.now(timezone.utc).isoformat()
def check(name,condition,actual):
    rows.append({"test_id":name,"status":"PASS" if condition else "FAIL","expected":name,"actual":actual});print(name,rows[-1]["status"],flush=True)
    if not condition:raise AssertionError(name)
def rpc(s,t,method,payload=None,legacy=False):
    r=s.post(t["url"]+"/api/method/smart_helpdesk."+("portal_queries." if legacy else "portal_workspace.")+method,json=payload or {},timeout=30)
    try:body=r.json()
    except ValueError:body={}
    return r,body.get("message"),body.get("exc_type")
def session(t,persona):
    a=t["accounts"][persona];s=c.session(a["email"],base=t["url"],password=a["password"])
    r=s.get(t["url"]+"/api/method/smart_helpdesk.portal_workspace.bootstrap",timeout=30)
    if r.status_code!=200:raise RuntimeError("BOOTSTRAP_HTTP_"+str(r.status_code))
    s.headers["X-Frappe-CSRF-Token"]=r.json()["message"]["data"]["csrf_token"];s.headers["Origin"]=t["url"]
    return s
def cmd(s,t,command,payload,key=None):
    r=s.post(t["url"]+"/api/method/smart_helpdesk.api.execute",json={"command":command,"payload":payload,"idempotency_key":key or str(uuid.uuid4())},timeout=40)
    try:b=r.json()
    except ValueError:b={}
    return r,b.get("message"),b.get("exc_type")
def ok(s,t,command,**payload):
    r,b,e=cmd(s,t,command,payload)
    if r.status_code!=200:raise RuntimeError(command+":"+str(r.status_code)+":"+str(e))
    return b
def past(seconds=2):return (datetime.now(timezone.utc)-timedelta(seconds=seconds)).isoformat()
def work(t,s,scope,request,estimate=True):
    existing=s.get(t["url"]+"/api/resource/SHD Request/"+request,timeout=30).json()["data"]
    if existing["status"]=="Received":ok(s,t,"triage",request=request,priority="Medium",reason="P3 HTTP synthetic diagnosis",owner=t["accounts"]["staff"]["email"],agreement=scope["agreement"])
    if not existing.get("acknowledged_at"):ok(s,t,"acknowledge",request=request,response="P3 customer response recorded",occurred_at=past())
    # Detail intentionally uses the customer-safe projection, not native internal snapshot.
    ss=session(t,"approver" if scope["key"]=="A" else "other")
    # Incident ID is needed by staff command; staff native GET is authorized.
    req=s.get(t["url"]+"/api/resource/SHD Request/"+request,timeout=30).json()["data"]
    wo=ok(s,t,"create_work_order",origin_kind="INCIDENT",origin=req["incident"],scope_text="P3 HTTP maintenance",package_key="MAIN")["name"]
    if estimate:ok(s,t,"propose_estimate",work_order_id=wo,lines=[{"item":"P3-SERVICE","quantity":"1","rate":"125000"}],currency="VND",expires_at=(datetime.now(timezone.utc)+timedelta(days=1)).isoformat())
    return wo
try:
    for tenant in state["tenants"]:
        key=tenant["key"];a,b=tenant["scopes"];approver=session(tenant,"approver");other=session(tenant,"other");viewer=session(tenant,"viewer");empty=session(tenant,"empty")
        r=approver.get(tenant["url"]+"/portal/requests/"+a["requests"][0],timeout=30)
        check(key+"-SPA-deep-link-shell",r.status_code==200 and 'type="module"' in r.text,{"http":r.status_code,"cache_control":r.headers.get("Cache-Control")})
        r,d,e=rpc(approver,tenant,"dashboard");check(key+"-dashboard-scoped-count",r.status_code==200 and sum(x["total"] for x in d["data"]["counts"])==22,{"http":r.status_code,"error":e,"counts":d["data"]["counts"] if d else None})
        r,d,e=rpc(approver,tenant,"requests",{"limit":20,"offset":0});check(key+"-list-page1",r.status_code==200 and len(d["data"]["items"])==20 and d["page"]["has_more"],{"http":r.status_code,"error":e})
        first=d["data"]["items"];_,d2,_=rpc(approver,tenant,"requests",{"limit":20,"offset":20});check(key+"-list-page2-no-duplicates",len(d2["data"]["items"])==2 and not d2["page"]["has_more"] and not set(x["name"] for x in first)&set(x["name"] for x in d2["data"]["items"]),{"second_count":len(d2["data"]["items"])})
        _,legacy,_=rpc(approver,tenant,"list_requests",{"limit":20,"offset":0},True);check(key+"-legacy-list-parity",[x["name"] for x in first]==[x["name"] for x in legacy["data"]["items"]],{})
        r,d,e=rpc(approver,tenant,"request_detail",{"request":a["requests"][0]});check(key+"-detail-positive",r.status_code==200 and d["data"]["request"]["source"]["name"]==a["requests"][0],{"http":r.status_code,"error":e})
        _,legacy,_=rpc(approver,tenant,"get_request",{"request":a["requests"][0]},True);check(key+"-legacy-detail-parity",legacy["data"]["request"]["source"]==d["data"]["request"]["source"],{})
        for method,payload in (("request_detail",{"request":b["requests"][0]}),("timeline",{"request":b["requests"][0]}),("files",{"request":b["requests"][0]}),("equipment_detail",{"equipment":b["equipment"]}),("request_detail",{"request":"nonexistent-p3"})):
            r,_,e=rpc(approver,tenant,method,payload);check(key+"-cross-customer-"+method+"-"+next(iter(payload.values()))[:6],r.status_code==403,{"http":r.status_code,"category":e})
        r,d,e=rpc(approver,tenant,"equipment_list");check(key+"-equipment-scoped",r.status_code==200 and [x["name"] for x in d["data"]["items"]]==[a["equipment"]],{"http":r.status_code,"error":e})
        r,d,e=rpc(approver,tenant,"timeline",{"request":a["requests"][0]});check(key+"-real-timeline-metadata",r.status_code==200 and len(d["data"]["items"])>=1 and not any({"payload","actor","command_id"}&set(x) for x in d["data"]["items"]),{"http":r.status_code,"event_ids":[x["name"] for x in d["data"]["items"]] if d else []})
        r,d,e=rpc(approver,tenant,"files",{"request":a["requests"][0]});check(key+"-private-files-list",r.status_code==200 and len(d["data"]["items"])==1,{"http":r.status_code,"error":e})
        r=approver.get(tenant["url"]+a["file"]["url"],timeout=30);check(key+"-private-file-download",r.status_code==200 and hashlib.sha256(r.content).hexdigest()==a["file"]["sha256"],{"http":r.status_code,"sha256":hashlib.sha256(r.content).hexdigest(),"cache_control":r.headers.get("Cache-Control")})
        r=other.get(tenant["url"]+a["file"]["url"],timeout=30);check(key+"-private-file-cross-customer-denied",r.status_code in (403,404),{"http":r.status_code})
        for method in ("dashboard","requests","equipment_list"):
            r,d,e=rpc(empty,tenant,method);check(key+"-empty-"+method,r.status_code==200 and (not d["data"].get("items") if method!="dashboard" else not d["data"]["counts"]),{"http":r.status_code,"error":e})
        original=approver.headers.pop("X-Frappe-CSRF-Token");r,_,_=rpc(approver,tenant,"requests");approver.headers["X-Frappe-CSRF-Token"]=original;check(key+"-CSRF-required",r.status_code in (400,403),{"http":r.status_code})
        for method,payload in (("requests",{"limit":1000}),("requests",{"offset":-1}),("requests",{"customer":b["customer"]}),("catalog",{"kind":"equipment","site":b["site"]})):
            r,_,e=rpc(approver,tenant,method,payload);check(key+"-forged-query-"+str(len(rows)),r.status_code in (400,403,417),{"http":r.status_code,"category":e})
        for dt in ("Company","Sales Invoice","Stock Entry","SHD Event","SHD Command","SHD Contact Authority"):
            r=approver.get(tenant["url"]+"/api/resource/"+dt,timeout=30)
            invisible = r.status_code in (403,404) or r.status_code==200 and r.json().get("data")==[]
            check(key+"-native-internal-denied-"+dt,invisible,{"http":r.status_code,"empty_list":r.status_code==200 and r.json().get("data")==[]})
        r,_,e=cmd(approver,tenant,"receive_request",{"company":tenant["company"],"customer":b["customer"],"site":b["site"],"equipment":b["equipment"],"subject":"P3 forged customer","reported_at":past(),"received_at":past()});check(key+"-forged-intake-denied",r.status_code==403,{"http":r.status_code,"category":e})
        staff=session(tenant,"staff")
        wo=work(tenant,staff,a,a["requests"][1]);_,d,_=rpc(approver,tenant,"request_detail",{"request":a["requests"][1]});quote=d["data"]["estimates"][0]
        check(key+"-estimate-capability",quote["can_decide"] and quote["amount"]=="125000.0",{"can_decide":quote["can_decide"],"amount":quote["amount"]})
        decision={"estimate":quote["source"]["name"],"binding_hash":quote["binding_hash"],"approve":True,"reason":"P3 HTTP approved customer estimate"}
        for persona in ("viewer","expired"):
            s=session(tenant,persona);_,d,_=rpc(s,tenant,"request_detail",{"request":a["requests"][1]});r,_,e=cmd(s,tenant,"decide_estimate",decision);check(key+"-"+persona+"-authority-denied",r.status_code==403 and not d["data"]["estimates"][0]["can_decide"],{"http":r.status_code,"category":e})
        keyid=str(uuid.uuid4());r,result,e=cmd(approver,tenant,"decide_estimate",decision,keyid);check(key+"-approve-positive",r.status_code==200 and result["status"]=="Approved",{"http":r.status_code,"category":e})
        r,replay,e=cmd(approver,tenant,"decide_estimate",decision,keyid);check(key+"-decision-replay-same-result",r.status_code==200 and replay==result,{"http":r.status_code})
        r,recovery,e=rpc(approver,tenant,"command_outcome",{"command":"decide_estimate","idempotency_key":keyid});check(key+"-reload-receipt-recovery",r.status_code==200 and recovery["data"]["result"]==result,{"http":r.status_code})
        r,_,e=cmd(approver,tenant,"decide_estimate",{**decision,"reason":"changed"},keyid);check(key+"-key-content-conflict",r.status_code in (400,417),{"http":r.status_code,"category":e})
        start=datetime.now(timezone.utc)+timedelta(hours=1)
        ok(staff,tenant,"assign",work_order_id=wo,technician=tenant["accounts"]["staff"]["email"],starts_at=start.isoformat(),ends_at=(start+timedelta(hours=1)).isoformat(),required_skill="P3-maintenance")
        visit=ok(staff,tenant,"start_visit",work_order_id=wo,occurred_at=past())["name"]
        ok(staff,tenant,"finish_visit",visit=visit,outcome="P3 synthetic completed",evidence={"pressure":"normal"},occurred_at=past(1))
        ok(staff,tenant,"restore",work_order_id=wo,criteria="P3 pressure check",measurements={"pressure":"normal"},occurred_at=past(0.1))
        acceptance={"work_order_id":wo,"evidence":"P3 customer accepts tested pump","occurred_at":past(0.05)}
        r,_,e=cmd(viewer,tenant,"accept_work",acceptance);check(key+"-accept-no-authority-denied",r.status_code==403,{"http":r.status_code})
        keyid=str(uuid.uuid4());r,result,e=cmd(approver,tenant,"accept_work",acceptance,keyid);check(key+"-accept-positive",r.status_code==200 and result["status"]=="Customer accepted",{"http":r.status_code,"category":e})
        r,replay,_=cmd(approver,tenant,"accept_work",acceptance,keyid);check(key+"-accept-replay",r.status_code==200 and result==replay,{"http":r.status_code})
        _,d,_=rpc(approver,tenant,"request_detail",{"request":a["requests"][1]});check(key+"-native-projection-synced",d["data"]["request"]["status"]=="Accepted" and not d["data"]["work_orders"][0]["can_accept"],{"status":d["data"]["request"]["status"]})
        _,d,_=rpc(approver,tenant,"requests",{"completed":True});check(key+"-completed-history",a["requests"][1] in [x["name"] for x in d["data"]["items"]],{})
        at=past();payload={"company":tenant["company"],"customer":a["customer"],"site":a["site"],"equipment":a["equipment"],"subject":"P3 HTTP concurrent intake "+str(uuid.uuid4()),"reported_at":at,"received_at":at};keyid=str(uuid.uuid4())
        ss=[session(tenant,"approver") for _ in range(2)]
        with concurrent.futures.ThreadPoolExecutor(2) as pool:replies=list(pool.map(lambda s:cmd(s,tenant,"receive_request",payload,keyid),ss))
        check(key+"-concurrent-intake-one-result",all(x[0].status_code==200 for x in replies) and replies[0][1]==replies[1][1],{"http":[x[0].status_code for x in replies],"result_names":[x[1].get("name") if x[1] else None for x in replies]})
    ta,tb=state["tenants"];sa=session(ta,"approver");sb=session(tb,"approver")
    r,_,e=rpc(sa,ta,"request_detail",{"request":tb["scopes"][0]["requests"][0]});check("cross-tenant-forged-ID",r.status_code==403,{"http":r.status_code})
    forged=c.session();forged.cookies.set("sid",sb.cookies.get("sid"));r=forged.get(ta["url"]+"/api/method/smart_helpdesk.portal_workspace.bootstrap",timeout=30);check("cross-tenant-SID-same-email-denied",r.status_code==200 and r.json()["message"]["data"]["user"] is None,{"http":r.status_code})
    r=sb.get(tb["url"]+tb["scopes"][0]["file"]["url"],timeout=30);check("same-filename-other-tenant-hash",r.status_code==200 and hashlib.sha256(r.content).hexdigest()!=ta["scopes"][0]["file"]["sha256"],{"http":r.status_code})
except Exception as error:
    rows.append({"test_id":"runner","status":"FAIL","expected":"Complete real HTTP suite","actual":type(error).__name__+": "+str(error)[:160]})
finally:
    c.close();failed=any(r["status"]=="FAIL" for r in rows)
    (args.evidence/"result.json").write_text(json.dumps({"run_id":args.evidence.name,"started_at":started,"finished_at":datetime.now(timezone.utc).isoformat(),"task_ids":["P3-T1","P3-T2","P3-T3","R-SEC","R-DOM"],"code_ref":{"sha":"ba8bc7c","branch":"saas","dirty":True,"artifact":"P3 closeout source manifest"},"layer":"real-HTTPS/native-MariaDB","environment":{"sites":[t["site_key"] for t in state["tenants"]]},"commands":[{"command":"portal_http.py","exit_code":int(failed)}],"results":rows,"limitations":["Browser, revoked grant/session/admission tested separately; no mock replaces native permissions"],"overall_status":"FAIL" if failed else "PASS"},ensure_ascii=False,indent=2)+"\n")
raise SystemExit(int(failed))
