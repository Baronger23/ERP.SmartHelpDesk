"""Allowlisted P3-owned synthetic operator. JSON input, redacted output only."""
import argparse
import json
import os
import signal
import sys
from datetime import timedelta
from pathlib import Path
REPO=Path(__file__).resolve().parents[3];sys.path.insert(0,str(REPO/"infra/provisioning-executor"))
from localio import owned
p=argparse.ArgumentParser();p.add_argument("action",choices=("reload","manifest","advance","grant","authority","session","flag","money-profile","revokable-persona","customer-role","limit-items"));p.add_argument("--runtime",required=True);args=p.parse_args()
root,marker=owned(args.runtime);state=json.loads((root/"operator/p3-fixtures.json").read_text());value=json.loads(sys.stdin.read() or "{}")
if os.geteuid()!=0 or not marker.get("synthetic") or not state.get("seeded") or state.get("owner")!="P3-customer-portal":raise RuntimeError("Owned seeded P3 required")
def reload():
    import frappe
    for tenant in state["tenants"]:
        os.chdir(root/"data/sites");frappe.cache=None;frappe.client_cache=None
        frappe.init(tenant["site_key"],sites_path=".");frappe.connect()
        frappe.client_cache.delete_value("app_hooks")
        frappe.clear_cache();frappe.destroy();frappe.cache=None;frappe.client_cache=None
    pid=int((root/"data-web.pid").read_text())
    if Path(f"/proc/{pid}/cwd").resolve()!=root/"data/sites":raise RuntimeError("PID ownership mismatch")
    os.kill(pid,signal.SIGHUP)
if args.action=="reload":reload();print(json.dumps({"owned_data_web_graceful_reload":True}))
elif args.action=="manifest":
    tenants=[]
    for tenant in state["tenants"]:
        tenants.append({k:v for k,v in tenant.items() if k!="accounts"}|{"accounts":{k:{"email":v["email"]} for k,v in tenant["accounts"].items()}})
    print(json.dumps({"owner":state["owner"],"synthetic":True,"tenants":tenants},ensure_ascii=False))
else:
    tenant=next(t for t in state["tenants"] if t["key"]==value["tenant"])
    config=root/"data/sites"/tenant["site_key"]/"site_config.json";cfg=json.loads(config.read_text())
    if cfg.get("shd_platform_tenant")!=tenant["tenant_id"]:raise RuntimeError("Binding mismatch")
    if args.action=="flag":
        if not isinstance(value["enabled"],bool):raise ValueError("Boolean flag required")
        cfg["shd_react_portal"]=int(value["enabled"]);config.write_text(json.dumps(cfg,indent=2)+"\n");reload();print(json.dumps({"flag":value["enabled"]}))
    else:
        import frappe
        from frappe.utils import now_datetime
        from smart_helpdesk.api import execute
        from smart_helpdesk.core import data
        import secrets
        os.chdir(root/"data/sites");frappe.init(tenant["site_key"],sites_path=".");frappe.connect();frappe.set_user(tenant["accounts"]["staff"]["email"])
        def call(command,**payload):return execute(command,payload,"p3-operator-"+secrets.token_hex(12))
        if args.action=="limit-items":
            frappe.set_user("Administrator")
            for index in range(201):
                code=f"P3-LIMIT-{index:03}"
                if not frappe.db.exists("Item",code):frappe.get_doc({"doctype":"Item","item_code":code,"item_name":code,"item_group":"Services","stock_uom":"Nos","is_stock_item":0}).insert()
            print(json.dumps({"native_service_items":201}))
        elif args.action=="customer-role":
            if value.get("persona")!="revokable" or not isinstance(value["enabled"],bool):raise RuntimeError("Dedicated revokable persona only")
            frappe.set_user("Administrator");user=frappe.get_doc("User",tenant["accounts"]["revokable"]["email"])
            if value["enabled"]:user.add_roles("AIS Customer Portal")
            else:user.remove_roles("AIS Customer Portal")
            print(json.dumps({"customer_role":value["enabled"]}))
        elif args.action=="revokable-persona":
            if "revokable" in tenant["accounts"]:raise RuntimeError("Persona already exists; preserve revoked history")
            frappe.set_user("Administrator")
            from frappe.utils.password import update_password
            email="revokable@p3.example.invalid";password=secrets.token_urlsafe(24)
            frappe.get_doc({"doctype":"User","email":email,"first_name":"P3 Revokable","user_type":"Website User","send_welcome_email":0,"roles":[{"role":"AIS Customer Portal"}]}).insert()
            update_password(email,password);tenant["accounts"]["revokable"]={"email":email,"password":password}
            scope=tenant["scopes"][0];common={k:scope[k] for k in ("company","customer","site")}
            scope["grants"]["revokable"]=call("register",record_type="SHD Access Grant",values={**common,"user":email,"resource_type":"All","actions":"read,operate"})["name"]
            scope["authorities"]["revokable"]=[]
            for right in ("Accept","Approve Cost"):
                scope["authorities"]["revokable"].append(call("register",record_type="SHD Contact Authority",values={**common,"user":email,"authority":right,"amount_limit":10000000,"valid_from":str(now_datetime()-timedelta(days=1)),"valid_until":str(now_datetime()+timedelta(days=10))})["name"])
            frappe.db.commit();(root/"operator/p3-fixtures.json").write_text(json.dumps(state,ensure_ascii=False,indent=2)+"\n");print(json.dumps({"persona":"revokable","site":tenant["site_key"],"scope":"A"}))
        elif args.action=="money-profile":
            frappe.set_user("Administrator")
            from smart_helpdesk.platform_bridge.bootstrap import configure_vnd_profile
            from smart_helpdesk.commercial import money_profile
            configure_vnd_profile();print(json.dumps({"site":tenant["site_key"],"profile":money_profile("VND")}))
        elif args.action=="advance":
            request=value["request"]
            if frappe.db.get_value("SHD Request",request,"company")!=tenant["company"]:raise RuntimeError("P3 request mismatch")
            req=frappe.get_doc("SHD Request",request);scope=next(s for s in tenant["scopes"] if s["site"]==req.site)
            if req.status=="Received":call("triage",request=request,priority="Medium",reason="P3 synthetic scope confirmed",owner=frappe.session.user,agreement=scope["agreement"])
            req.reload()
            if not req.acknowledged_at:call("acknowledge",request=request,response="P3 đơn vị bảo trì đã tiếp nhận",occurred_at=str(now_datetime()-timedelta(seconds=1)))
            wo=call("create_work_order",origin_kind="INCIDENT",origin=req.incident,scope_text="P3 kiểm tra và khôi phục bơm",package_key="MAIN")["name"]
            if value["stage"]=="estimate":
                estimate=call("propose_estimate",work_order_id=wo,lines=[{"item":"P3-SERVICE","quantity":"1","rate":"125000"}],currency="VND",expires_at=str(now_datetime()+timedelta(days=2)))
                print(json.dumps({"request":request,"work_order":wo,"estimate":estimate},ensure_ascii=False))
            elif value["stage"]=="restore":
                order=frappe.get_doc("SHD Work Order",wo)
                if order.status=="Planned":
                    start=now_datetime()+timedelta(hours=2*frappe.db.count("SHD Work Order"));call("assign",work_order_id=wo,technician=frappe.session.user,starts_at=str(start),ends_at=str(start+timedelta(hours=1)),required_skill="P3-maintenance")
                visit=call("start_visit",work_order_id=wo,occurred_at=str(now_datetime()-timedelta(seconds=1)))["name"]
                call("finish_visit",visit=visit,outcome="P3 test completed",evidence={"pressure":"P3 synthetic stable"},occurred_at=str(now_datetime()-timedelta(milliseconds=200)))
                call("restore",work_order_id=wo,criteria="P3 synthetic pressure check",measurements={"pressure":"normal"},occurred_at=str(now_datetime()-timedelta(milliseconds=50)))
                print(json.dumps({"request":request,"work_order":wo,"visit":visit,"status":"Technically complete"}))
            elif value["stage"]=="close":print(json.dumps(call("close_request",request=request,reason="P3 acceptance completed")))
            else:raise ValueError("Unsupported stage")
        elif args.action=="grant":
            scope=next(s for s in tenant["scopes"] if s["key"]==value["scope"]);name=scope["grants"][value["persona"]]
            if value["kind"]!="revoke":raise ValueError("Only audited revoke; create a new fixture grant to restore")
            print(json.dumps(call("revoke",record_type="SHD Access Grant",name=name,reason="P3 synthetic revoke-after-read test")))
        elif args.action=="authority":
            scope=next(s for s in tenant["scopes"] if s["key"]==value["scope"])
            for name in scope["authorities"][value["persona"]]:call("revoke",record_type="SHD Contact Authority",name=name,reason="P3 synthetic authority revoke-after-read")
            print(json.dumps({"authority_revoked":True}))
        elif args.action=="session":
            from frappe.sessions import clear_sessions
            clear_sessions(user=tenant["accounts"][value["persona"]]["email"]);print(json.dumps({"session_revoked":True}))
        frappe.db.commit();frappe.destroy()
