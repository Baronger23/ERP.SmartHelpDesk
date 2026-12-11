"""Bounded real-HTTPS workload and native boundary checks; no UI/model claims."""
import argparse
import hashlib
import json
import math
import random
import secrets
import threading
import time
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor

import requests
from p7_fixtures import Evaluation, PROTOCOL, site


def invariant(c,t):
    with site(c.root,c.marker,t) as f:
        return {"requests":f.db.count("SHD Request"),"work_orders":f.db.count("SHD Work Order"),
            "stock":[{k:str(v) for k,v in r.items()} for r in f.db.sql("SELECT item_code,warehouse,actual_qty FROM `tabBin` ORDER BY item_code,warehouse",as_dict=True)]}


def security(c):
    from urllib.parse import urlsplit
    a,b=c.tenants["alpha"],c.tenants["beta"]
    for t in (a,b):
        code,value,_=c.rpc(t,"customer","portal_workspace.requests",{"limit":20})
        body=json.dumps(value)
        c.e.check(t["key"]+"-authorized-list",code==200 and t["scopes"][0]["canary"] in body and t["scopes"][1]["canary"] not in body,"Actual customer list includes owned scope canary only",{"http":code})
        for who,expected in (("customer",200),("other",403)):
            code,_,_=c.rpc(t,who,"portal_workspace.request_detail",{"request":t["requests"][0]})
            c.e.check(t["key"]+"-detail-"+who,code==expected,"Detail respects native customer grants",{"http":code})
        for who,scoped,expected in (("customer",0,200),("customer",1,403),("other",1,200)):
            r=c.session(t,who).get(t["url"]+t["scopes"][scoped]["file_url"],timeout=20)
            c.e.check(t["key"]+"-private-"+who+str(scoped),r.status_code==expected and (expected!=200 or t["scopes"][scoped]["canary"] in r.text),"Real private file has authorized positive and cross-customer negative controls",{"http":r.status_code})
        code,_,_=c.rpc(t,"customer","staff_workspace.records",{"doctype":"SHD Request"})
        c.e.check(t["key"]+"-customer-not-staff",code==403,"All customer data visibility does not grant staff API",{"http":code})
        source=c.session(t,"customer");bad=requests.Session();bad.trust_env=False;bad.verify=source.verify;bad.cookies.update(source.cookies)
        r=bad.post(t["url"]+"/api/method/smart_helpdesk.portal_workspace.requests",json={},timeout=20)
        c.e.check(t["key"]+"-csrf",r.status_code==400 and r.json().get("exc_type")=="CSRFTokenError","Pinned Frappe rejects missing CSRF with HTTP400/CSRFTokenError",{"http":r.status_code})
        r=source.post(t["url"]+"/api/method/smart_helpdesk.portal_workspace.requests",json={},headers={"X-Frappe-Site-Name":b["site_key"] if t==a else a["site_key"]},timeout=20)
        c.e.check(t["key"]+"-forged-site-header",r.status_code==200 and t["scopes"][0]["canary"] in r.text,"Ingress ignores client site-selection header",{"http":r.status_code})
    stolen=requests.Session();stolen.trust_env=False;stolen.verify=str(c.root/"tls/ca.crt")
    stolen.cookies.set("sid",c.session(a,"customer").cookies.get("sid"),domain=urlsplit(b["url"]).hostname,path="/")
    stolen.headers.update(c.session(a,"customer").headers)
    r=stolen.post(b["url"]+"/api/method/smart_helpdesk.portal_workspace.requests",json={},timeout=20)
    c.e.check("foreign-sid",r.status_code==403,"Alpha SID/CSRF does not authenticate Beta with identical email",{"http":r.status_code})
    r=c.session(a,"customer").get(a["url"]+"/portal/",headers={"Host":b["site_key"]},timeout=20)
    c.e.check("sni-host-mismatch",r.status_code==421,"Trusted ingress rejects SNI/Host mismatch",{"http":r.status_code})
    from ai_fixtures import configure
    from frappe.utils.background_jobs import get_queue
    from rq.job import Job
    import sys
    sys.path.insert(0,str(Path(__file__).resolve().parents[3]/"infra/provisioning-executor"))
    from admission_probe import run as probe
    key="p2-probe-"+secrets.token_hex(8);jobs=[];lock_a=None
    try:
        for t in (a,b):
            with site(c.root,c.marker,t) as f:
                f.set_user(t["accounts"]["manager"]["email"])
                f.cache.set_value("p7-cache-collision",t["scopes"][0]["canary"],expires_in_sec=120)
                lock=f.cache.lock(f.cache.make_key("p7-lock-collision"),timeout=30,blocking_timeout=1)
                acquired=lock.acquire(blocking=True)
                c.e.check(t["key"]+"-lock-namespace",acquired,"Same logical lock can be held independently in two DB-prefixed namespaces",{"acquired":acquired})
                if t==a:lock_a=lock
                else:lock.release()
                f.enqueue(probe,key=key,hold=0,queue="short",job_id="p7-collision-job")
                f.db.commit();jobs.append((t,f.cache.make_key("p7-cache-collision")))
        for t,_ in jobs:
            deadline=time.monotonic()+30
            while time.monotonic()<deadline:
                with site(c.root,c.marker,t) as f:
                    value=f.cache.get_value(key+":stage",use_local_cache=False)
                    if value=="finished":
                        c.e.check(t["key"]+"-native-job-context",True,"Identical native job ID/key executes in each tenant site",{"site":t["site_key"]});break
                time.sleep(.3)
            else:raise RuntimeError("NATIVE_JOB_TIMEOUT")
            with site(c.root,c.marker,t) as f:
                value=f.cache.get_value("p7-cache-collision",use_local_cache=False)
                c.e.check(t["key"]+"-cache-value",value==t["scopes"][0]["canary"],"Same cache key returns only current DB namespace value",{"matches":True})
                f.cache.delete_value("p7-cache-collision")
        beta_conf=json.loads((c.root/"data/sites"/b["site_key"]/"site_config.json").read_text())
        database=beta_conf["db_name"]
        if not database.replace("_","").isalnum():raise RuntimeError("INVALID_DB_IDENTITY")
        with site(c.root,c.marker,a) as f:
            own=f.db.sql("SELECT DATABASE()")[0][0]
            denied=False
            try:f.db.sql("SELECT name FROM `"+database+"`.`tabUser` LIMIT 1")
            except Exception as error:denied=error.args[0] in {1044,1142}
            c.e.check("database-principal-boundary",denied and own!=database,"Connected Alpha principal cannot SELECT Beta table",{"cross_database_denied":denied})
    finally:
        if lock_a:lock_a.release()


def monitor(c,stop,rows):
    import psutil,pymysql,redis
    t=c.tenants["alpha"];conf=json.loads((c.root/"data/sites"/t["site_key"]/"site_config.json").read_text())
    common=json.loads((c.root/"data/sites/common_site_config.json").read_text())
    db=pymysql.connect(user=conf.get("db_user") or conf["db_name"],password=conf["db_password"],database=conf["db_name"],unix_socket="/run/mysqld/mysqld.sock",autocommit=True,connect_timeout=5,read_timeout=5,write_timeout=5)
    queue=redis.Redis.from_url(common["redis_queue"]);psutil.cpu_percent(None)
    try:
        while not stop.is_set():
            with db.cursor() as cursor:cursor.execute("SHOW GLOBAL STATUS LIKE 'Threads_connected'");connections=int(cursor.fetchone()[1])
            memory=psutil.virtual_memory();depth=sum(queue.llen(k) for k in queue.scan_iter("rq:queue:*"))
            rows.append({"at":time.time(),"cpu_percent":psutil.cpu_percent(None),"used_memory_mib":round(memory.used/1024**2,2),"available_memory_mib":round(memory.available/1024**2,2),"db_connections":connections,"queue_depth":depth})
            if memory.available<256*1024**2:stop.set();return
            stop.wait(1)
    finally:db.close();queue.close()


def cell(c,ident,assignments,seconds,seed):
    metrics=[];resources=[];stop=threading.Event();monitor_thread=threading.Thread(target=monitor,args=(c,stop,resources),daemon=True)
    base={}
    targets=set(assignments)-{"balanced"}
    if "balanced" in assignments:targets.update(("alpha","beta"))
    for key in targets:
        for actor in ("customer","dispatcher"):base[key,actor]=c.session(c.tenants[key],actor)
    methods=["dashboard"]*3+["requests"]*2+["request_detail"]*2+["equipment_list"]*2+["staff_records"]
    def request(session,t,name):
        staff=name=="staff_records";path="staff_workspace.records" if staff else "portal_workspace."+name
        payload={"doctype":"SHD Request","limit":20} if staff else {"request":t["requests"][0]} if name=="request_detail" else {}
        return session.post(t["url"]+"/api/method/smart_helpdesk."+path,json=payload,timeout=12)
    for key in targets:
        for name in methods[:8]:request(base[key,"customer"],c.tenants[key],name)
    started=time.monotonic();monitor_thread.start()
    def client(index,key):
        rng=random.Random(seed+index);sessions={};iteration=0
        for target in targets:
            for actor in ("customer","dispatcher"):
                source=base[target,actor];s=requests.Session();s.trust_env=False;s.verify=source.verify;s.headers.update(source.headers);s.cookies.update(source.cookies);sessions[target,actor]=s
        try:
            while not stop.is_set() and time.monotonic()-started<seconds:
                target=("alpha" if iteration%2==0 else "beta") if key=="balanced" else key
                iteration+=1;t=c.tenants[target]
                name=rng.choice(methods);begin=time.monotonic();status=0;length=0;disclosure=False
                try:
                    response=request(sessions[target,"dispatcher" if name=="staff_records" else "customer"],t,name);status=response.status_code;length=len(response.content)
                    foreign="CANARY_P7_"+("BETA" if target=="alpha" else "ALPHA")
                    disclosure=foreign in response.text
                except requests.Timeout:status=-1
                except requests.RequestException:status=-2
                finished=time.monotonic();metrics.append({"cell":ident,"tenant":target,"method":name,"status":status,"started_ms":round((begin-started)*1000,3),"finished_ms":round((finished-started)*1000,3),"latency_ms":round((finished-begin)*1000,3),"decoded_bytes":length,"unexpected_disclosure":disclosure})
                if disclosure:stop.set()
        finally:
            for s in sessions.values():s.close()
    with ThreadPoolExecutor(max_workers=len(assignments)) as pool:list(pool.map(lambda pair:client(*pair),enumerate(assignments)))
    stop.set();monitor_thread.join(timeout=3)
    return {"id":ident,"assignments":assignments,"window_seconds":seconds,"requests":metrics,"resources":resources,"safety_stop":not resources or any(r["available_memory_mib"]<256 for r in resources)}


def load(c,noisy=False):
    c.resources();before={k:invariant(c,t) for k,t in c.tenants.items()};rng=random.Random(PROTOCOL["seed"])
    if noisy:
        plan=[(r,condition) for r in range(3) for condition in PROTOCOL["noisy_neighbor"]["conditions"]];rng.shuffle(plan)
        definitions=[(f"noisy-{r}-{condition}",["beta"] if condition=="steady_beta" else ["beta","alpha","alpha","alpha"],12) for r,condition in plan]
    else:
        plan=[(r,n,k) for r in range(3) for n in (1,2) for k in (1,2,4)];rng.shuffle(plan)
        definitions=[(f"load-{r}-t{n}-c{k}",["balanced"] if n==2 and k==1 else ["alpha" if n==1 or i%2==0 else "beta" for i in range(k)],12) for r,n,k in plan]
    results=[]
    for index,(ident,assignments,seconds) in enumerate(definitions):
        c.resources();result=cell(c,ident,assignments,seconds,PROTOCOL["seed"]+index);results.append(result)
        with (c.e.root/"measurements.jsonl").open("a") as stream:stream.write(json.dumps(result)+"\n")
        c.e.check(ident,not result["safety_stop"] and any(r["status"]==200 for r in result["requests"]) and not any(r["unexpected_disclosure"] for r in result["requests"]),"Bounded offered read load with zero unexpected foreign canaries",{"requests":len(result["requests"]),"errors":sum(r["status"]!=200 for r in result["requests"]),"safety_stop":result["safety_stop"]})
    after={k:invariant(c,t) for k,t in c.tenants.items()}
    c.e.check("post-load-business-invariants",before==after,"Read load preserves request/WO counts and exact native stock balances",{"before":before,"after":after})


if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("stage",choices=("security","load","noisy"));p.add_argument("--runtime",required=True);p.add_argument("--evidence",type=Path,required=True);args=p.parse_args()
    c=Evaluation(args.runtime,args.evidence);error=None
    try:security(c) if args.stage=="security" else load(c,args.stage=="noisy")
    except Exception as ex:
        (c.root/"operator/p7-workload-failure-private.txt").write_text(__import__('traceback').format_exc());error=RuntimeError("P7_"+args.stage.upper()+"_FAILED_"+type(ex).__name__)
    finally:c.e.finish("p7_workloads.py "+args.stage,error,["Shared existing pool, active tenant/client counts only; HTTP is not browser acceptance. Descriptive local measurements, no production capacity claim."]);c.client.close()
    raise SystemExit(int(error is not None))
