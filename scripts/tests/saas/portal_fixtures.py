"""Synthetic P3 fixture operator, restricted to freshly provisioned owned sites.

Native User/Customer/Item setup; SHD data only through existing commands. Not an
installed module/HTTP API. Credentials stay in the operator directory.
"""
import argparse
import hashlib
import json
import os
import secrets
import signal
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO / "infra/provisioning-executor"))
from localio import owned

p=argparse.ArgumentParser();p.add_argument("--runtime",required=True);p.add_argument("--evidence",type=Path,required=True);args=p.parse_args()
root,marker=owned(args.runtime)
if os.geteuid()!=0 or not marker.get("synthetic"):raise RuntimeError("Owned synthetic root required")
path=root/"operator/p3-fixtures.json";state=json.loads(path.read_text())
if state.get("owner")!="P3-customer-portal" or len(state.get("tenants",[]))!=2:raise RuntimeError("P3 ownership required")
if state.get("seeded"):raise RuntimeError("Never reset an existing P3 fixture")
args.evidence.mkdir(parents=True,exist_ok=False)
started=datetime.now(timezone.utc).isoformat();rows=[]
import frappe
from frappe.utils import now_datetime
from frappe.utils.password import update_password
from smart_helpdesk.api import execute

def call(command,**payload):return execute(command,payload,"p3-fixture-"+secrets.token_hex(12))
def master(dt,**values):return call("register",record_type=dt,values=values)["name"]
def record(test,condition,actual):
    rows.append({"test_id":test,"status":"PASS" if condition else "FAIL","expected":"Owned synthetic fixtures via valid native/command boundaries","actual":actual})
    print(test,rows[-1]["status"],flush=True)
    if not condition:raise AssertionError(test)
try:
    for tenant in state["tenants"]:
        site=tenant["site_key"]
        config=root/"data/sites"/site/"site_config.json";cfg=json.loads(config.read_text())
        if cfg.get("shd_platform_tenant")!=tenant["tenant_id"] or cfg.get("shd_platform_license_state")!="Active":raise RuntimeError("Binding mismatch")
        cfg["shd_react_portal"]=1;config.write_text(json.dumps(cfg,indent=2)+"\n")
        os.chdir(root/"data/sites");frappe.cache=None;frappe.client_cache=None;frappe.init(site,sites_path=".");frappe.connect();frappe.set_user("Administrator")
        record("P3-empty-bootstrap-"+tenant["key"],frappe.db.count("Customer")==0 and frappe.db.count("SHD Request")==0,{"customers":frappe.db.count("Customer"),"requests":frappe.db.count("SHD Request")})
        company=frappe.get_all("Company",pluck="name")[0];tenant["company"]=company
        accounts={}
        for key,role,system in (("approver","AIS Customer Portal",False),("viewer","AIS Customer Portal",False),("other","AIS Customer Portal",False),("expired","AIS Customer Portal",False),("empty","AIS Customer Portal",False),("staff","AIS Service Manager",True)):
            email=key+"@p3.example.invalid";password=secrets.token_urlsafe(24)
            frappe.get_doc({"doctype":"User","email":email,"first_name":"P3 "+key.title(),"user_type":"System User" if system else "Website User","send_welcome_email":0,"roles":[{"role":role}]}).insert()
            update_password(email,password);accounts[key]={"email":email,"password":password}
        tenant["accounts"]=accounts
        master("SHD Access Grant",company=company,user=accounts["staff"]["email"],resource_type="All",actions="read,operate")
        now=now_datetime();start=now-timedelta(days=2);end=now+timedelta(days=20)
        master("SHD Technician",company=company,user=accounts["staff"]["email"],skills=["P3-maintenance"],available_from=str(start),available_until=str(end))
        frappe.get_doc({"doctype":"Item","item_code":"P3-SERVICE","item_name":"P3 synthetic maintenance service","item_group":"Services","stock_uom":"Nos","is_stock_item":0}).insert()
        scopes=[]
        for scopekey in ("A","B"):
            customer=frappe.get_doc({"doctype":"Customer","customer_name":"P3 Customer "+scopekey,"customer_type":"Company","customer_group":"Commercial","territory":"All Territories"}).insert().name
            common={"company":company,"customer":customer}
            location=master("SHD Site",**common,title="P3 "+tenant["key"]+" · Site "+scopekey,address="Synthetic industrial site "+scopekey)
            common["site"]=location
            eq=master("SHD Equipment",**common,equipment_code="P3-PUMP-"+scopekey,model="P3 "+tenant["key"]+" Pump "+scopekey,serial_number="P3-serial-"+scopekey)
            policy={"anchor":"received_at","timezone":"Asia/Ho_Chi_Minh","calendar":"24x7","response_minutes":30,"restoration_minutes":240,"pause_policy":"No pause","callback_window_hours":24}
            agreement=master("SHD Agreement",**common,title="P3 maintenance "+scopekey,equipment=eq,service_type="Repair",valid_from=str(start),valid_until=str(end),policy=policy)
            call("activate",record_type="SHD Agreement",name=agreement)
            users=("approver","viewer","expired") if scopekey=="A" else ("other",)
            grants={};authorities={}
            for user in users:
                grants[user]=master("SHD Access Grant",**common,user=accounts[user]["email"],resource_type="All",actions="read,operate")
                if user in ("approver","expired"):
                    authorities[user]=[]
                    for right in ("Accept","Approve Cost"):
                        authorities[user].append(master("SHD Contact Authority",**common,user=accounts[user]["email"],authority=right,amount_limit=10000000,valid_from=str(start),valid_until=str(end if user=="approver" else now-timedelta(hours=1))))
            intake_user="approver" if scopekey=="A" else "other"
            frappe.set_user(accounts[intake_user]["email"])
            requests=[]
            for number in range(1,23):
                at=str(now-timedelta(minutes=10)+timedelta(seconds=number))
                requests.append(call("receive_request",**common,equipment=eq,subject=f"P3 {tenant['key']} scope {scopekey} — kiểm tra bơm {number:02}",reported_at=at,received_at=at)["name"])
            frappe.set_user("Administrator")
            content=f"P3 {tenant['key']} scope {scopekey} private attachment\n".encode()
            file=frappe.get_doc({"doctype":"File","file_name":"p3-report-"+scopekey+".txt","is_private":1,"attached_to_doctype":"SHD Request","attached_to_name":requests[0],"content":content}).insert(ignore_permissions=True)
            scopes.append({**common,"key":scopekey,"equipment":eq,"agreement":agreement,"requests":requests,"grants":grants,"authorities":authorities,"file":{"name":file.name,"url":file.file_url,"sha256":hashlib.sha256(content).hexdigest()}})
        tenant["scopes"]=scopes
        frappe.clear_cache();frappe.db.commit();frappe.destroy();frappe.cache=None;frappe.client_cache=None
        path.write_text(json.dumps(state,ensure_ascii=False,indent=2)+"\n");path.chmod(0o600)
        record("P3-scope-fixtures-"+tenant["key"],True,{"site":site,"customers":2,"requests":44,"same_user_emails_across_sites":True,"accounts":list(accounts)})
    state["seeded"]=True;path.write_text(json.dumps(state,ensure_ascii=False,indent=2)+"\n");path.chmod(0o600)
    pid=int((root/"data-web.pid").read_text());cwd=Path(f"/proc/{pid}/cwd").resolve()
    if cwd!=root/"data/sites":raise RuntimeError("Owned data web PID mismatch")
    os.kill(pid,signal.SIGHUP) # graceful worker reload for new hooks; retain sessions/other processes
except Exception as error:
    if getattr(frappe.local,"db",None):frappe.db.rollback()
    # No traceback/locals in evidence. Private native stderr is outside Git.
    rows.append({"test_id":"runner","status":"FAIL","actual":type(error).__name__+": "+str(error)[:160]})
finally:
    failed=any(r["status"]=="FAIL" for r in rows)
    (args.evidence/"result.json").write_text(json.dumps({"run_id":args.evidence.name,"started_at":started,"finished_at":datetime.now(timezone.utc).isoformat(),"task_ids":["P3-fixtures"],"code_ref":{"sha":"ba8bc7c","branch":"saas","dirty":True,"artifact":"P3 closeout source manifest"},"layer":"native","environment":{"runtime":"Owned P3 sites in dec09a"},"commands":[{"command":"portal_fixtures.py","exit_code":int(failed)}],"results":rows,"limitations":["Initial fixture native setup, not browser acceptance; private credentials stay in operator/p3-fixtures.json"],"overall_status":"FAIL" if failed else "PASS"},ensure_ascii=False,indent=2)+"\n")
raise SystemExit(int(failed))
