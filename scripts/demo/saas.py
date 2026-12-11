"""Operator for the local showcase; credentials stay outside the repository.

Run with Main Bench's Python as WSL root. Provisioning uses the real approval
API; this CLI cannot reset, drop, adopt or rename an existing tenant.
"""
import argparse
import contextlib
import grp
import hashlib
import json
import os
import pwd
import secrets
import sys
import time
import uuid
from decimal import Decimal
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(REPO / "infra/provisioning-executor"), str(REPO / "scripts/tests/saas")]
from localio import atomic_json, owned
from permissions import site_permissions, tree
from platform_client import PlatformClient

OWNER = "shd-local-showcase-v1"


@contextlib.contextmanager
def database(root, marker, plane, site):
    import frappe
    previous = Path.cwd()
    os.environ["FRAPPE_BENCH_ROOT"] = str(root / plane)
    os.chdir(root / plane / "sites")
    frappe.cache = frappe.client_cache = None
    frappe.init(site, sites_path=".")
    frappe.connect()
    frappe.set_user("Administrator")
    try:
        yield frappe
    finally:
        frappe.destroy()
        os.chdir(previous)
        if plane == "data":
            site_permissions(root, site)
        tree(root / plane / "logs", pwd.getpwnam(marker["identities"][plane]).pw_uid,
             grp.getgrnam(marker["groups"][plane]).gr_gid, 0o2770, 0o660)


def load(runtime):
    root, marker = owned(runtime)
    if (os.geteuid() != 0 or not marker.get("synthetic") or not marker.get("identities")
            or marker["domain_suffix"] != "smarthelpdesk.localhost"
            or marker["control_site"] != "console.smarthelpdesk.localhost"):
        raise ValueError("HARDENED_LOCAL_SHOWCASE_RUNTIME_REQUIRED")
    path = root / "operator/showcase.json"
    state = json.loads(path.read_text()) if path.exists() else {"owner": OWNER, "tenants": []}
    if state.get("owner") != OWNER:
        raise ValueError("SHOWCASE_OWNER_MISMATCH")
    return root, marker, path, state


def hosts(marker):
    """Only append these three exact loopback names; preserve other entries."""
    path = Path("/etc/hosts")
    original = text = path.read_text()
    for label in ("console", "ais", "bms", "minhphat"):
        host = label + "." + marker["domain_suffix"]
        entries = [line.split("#")[0].split() for line in text.splitlines()]
        matches = [row[0] for row in entries if len(row)>1 and host in row[1:]]
        if any(address not in {"127.0.0.1", "::1"} for address in matches):
            raise ValueError("HOSTNAME_CONFLICT:" + host)
        if not matches:
            text += f"\n127.0.0.1 {host} # shd-showcase-{marker['run_id']}\n"
    if text != original:
        path.write_text(text)


def seed(root, marker, path, state, profiles=("ais", "bms")):
    from smart_helpdesk.saas_demo import PROFILES
    from frappe.utils.password import update_password
    hosts(marker)
    # Named applicants are different CP identities, one per company.
    with database(root, marker, "control", marker["control_site"]) as f:
        for key, profile in PROFILES.items():
            if key not in profiles:
                continue
            t = next((x for x in state["tenants"] if x["key"] == key), None)
            if t:
                if t["company"] != profile["company"] or t["owner_email"] != "admin@"+key+".example":
                    raise ValueError("SHOWCASE_APPLICANT_MISMATCH")
                if not f.db.exists("User",t["owner_email"]):
                    # Resume an interrupted first-user transaction with its saved identity.
                    f.get_doc({"doctype":"User","email":t["owner_email"],"first_name":profile["names"][0],
                               "user_type":"Website User","send_welcome_email":0,
                               "roles":[{"role":"SHD Tenant Owner"}]}).insert(ignore_permissions=True)
                    update_password(t["owner_email"],t["owner_password"])
                    f.db.commit()
                continue
            email = "admin@" + key + ".example"
            if f.db.exists("User", email):
                raise ValueError("UNOWNED_APPLICANT_EXISTS:" + key)
            password = secrets.token_urlsafe(24)
            f.get_doc({"doctype":"User","email":email,"first_name":profile["names"][0],
                       "user_type":"Website User","send_welcome_email":0,
                       "roles":[{"role":"SHD Tenant Owner"}]}).insert(ignore_permissions=True)
            update_password(email, password)
            t = {"key":key,"company":profile["company"],"owner_email":email,"owner_password":password,
                 "register_key":str(uuid.uuid4()),"approve_key":str(uuid.uuid4())}
            # Persist recovery state before committing its corresponding user.
            state["tenants"].append(t)
            atomic_json(path, state)
            f.db.commit()
    client = PlatformClient(root)
    try:
        admin = client.session("admin")
        for t in state["tenants"]:
            if t["key"] not in profiles:
                continue
            key = t["key"]
            if not t.get("tenant_id"):
                owner = client.session(t["owner_email"], password=t["owner_password"])
                code, dto, error = client.rpc(owner, "request_tenant", {"payload": {
                    "slug":key,"display_name":t["company"],"region":"local","profile":"vn-vnd-1",
                    "activation_policy":"Approval","admin_email":t["owner_email"],
                    "contact_name":PROFILES[key]["names"][0],
                    "requirements":"Bộ dữ liệu tổng hợp để trình diễn dịch vụ bảo trì B2B; không phải doanh nghiệp hoặc giao dịch thực."},
                    "idempotency_key":t["register_key"]}, True)
                if code not in {200,201}:
                    raise ValueError("REGISTRATION_FAILED:" + str(error))
                t.update(tenant_id=dto["tenant"]["tenant_id"],site_key=key+"."+marker["domain_suffix"])
                atomic_json(path, state)
            dto = client.tenant(admin, t["tenant_id"])
            if dto["onboarding"]["status"] == "Requested":
                intent = t.setdefault("approve_intent", {"payload": {
                    "tenant_id":t["tenant_id"],"kind":"confirm","expected_version":dto["version"],
                    "reason":"Phê duyệt doanh nghiệp mô phỏng cho buổi trình diễn local"},"idempotency_key":t["approve_key"]})
                atomic_json(path, state)
                code, operation, error = client.rpc(admin, "request_operation", intent, True)
                if code not in {200,202}:
                    raise ValueError("APPROVAL_FAILED:" + str(error))
            deadline = time.monotonic()+1200
            while time.monotonic()<deadline:
                dto = client.tenant(admin, t["tenant_id"])
                if dto["lifecycle"]=="Active":
                    break
                if dto["lifecycle"] in {"Failed","ManualReview","Archived","Suspended"}:
                    raise ValueError("SHOWCASE_TENANT_REQUIRES_REVIEW:"+dto["lifecycle"])
                time.sleep(2)
            else:
                raise ValueError("SHOWCASE_PROVISION_TIMEOUT")
            t["url"] = dto["site_url"]
            atomic_json(path, state)
            print(key+": tenant Active", flush=True)
            config_path = root / "data/sites" / t["site_key"] / "site_config.json"
            config = json.loads(config_path.read_text())
            if config.get("shd_platform_tenant") != t["tenant_id"]:
                raise ValueError("TENANT_BINDING_MISMATCH")
            if config.get("shd_showcase_profile") not in {None,key}:
                raise ValueError("SHOWCASE_PROFILE_MISMATCH")
            if not config.get("shd_showcase_profile"):
                atomic_json(config_path, {**config,"shd_showcase_profile":key})
            site_permissions(root,t["site_key"])
            with database(root, marker, "data", t["site_key"]) as f:
                from smart_helpdesk.saas_demo import seed as seed_business
                report = seed_business(key)
                # Export durable DB manifest after commit; a retry does no business writes.
                atomic_json(root/"data/sites"/t["site_key"]/"private/shd-showcase-v1.json", report)
                accounts = t.setdefault("accounts", {})
                for role, account in report["accounts"].items():
                    if role not in accounts:
                        password = secrets.token_urlsafe(24)
                        accounts[role] = {**account,"password":password}
                        # Save before password update; replay can finish the same value.
                        atomic_json(path,state)
                    if not accounts[role].get("configured"):
                        update_password(account["email"],accounts[role]["password"])
                        f.db.commit()
                        accounts[role]["configured"] = True
                        atomic_json(path,state)
                # The native bootstrap owner gets ERP master administration via explicit setup.
                owner = f.get_doc("User",t["owner_email"])
                if "Sales Master Manager" not in f.get_roles(t["owner_email"]):
                    owner.add_roles("Sales Master Manager")
                f.db.commit()
                t["seeded"] = True
                t["summary"] = {k:report[k] for k in ("counts","checks","stock","invoice_total","paid","outstanding")}
                atomic_json(path,state)
                print(key+(": existing business data and passwords preserved" if report.get("reused") else ": 15 requests, 12 work orders, submitted invoice/payment, stock and GL reconciled"),flush=True)
    finally:
        client.close()


def verify(root, marker, state):
    """Read-only current-state oracle, including role login and tenant isolation."""
    if len(state["tenants"])<2 or not all(t.get("seeded") for t in state["tenants"]):
        raise ValueError("BOTH_SHOWCASE_TENANTS_MUST_BE_SEEDED")
    checks = []
    client = PlatformClient(root)
    try:
        admin = client.session("admin")
        for t in state["tenants"]:
            dto = client.tenant(admin,t["tenant_id"])
            if dto["lifecycle"]!="Active":
                raise ValueError("TENANT_NOT_ACTIVE:"+t["key"])
            with database(root,marker,"data",t["site_key"]) as f:
                expected=json.loads(f.db.get_default("shd_showcase_manifest_v1"))
                invoices=f.get_all("Sales Invoice",filters={"company":t["company"],"docstatus":1},fields=["name","grand_total","outstanding_amount"])
                gl=f.db.sql("SELECT COALESCE(SUM(debit)-SUM(credit),0) FROM `tabGL Entry` WHERE company=%s AND is_cancelled=0",t["company"])[0][0]
                assert Decimal(str(gl))==0,"Unbalanced GL"
                # Reconcile current ledgers, allowing valid later presenter edits.
                # Never compare live state only to a cached seed-time PASS flag.
                stock_rows=f.db.sql("SELECT b.item_code,b.warehouse,b.actual_qty,COALESCE(s.qty,0) ledger_qty FROM `tabBin` b JOIN `tabWarehouse` w ON w.name=b.warehouse LEFT JOIN (SELECT item_code,warehouse,SUM(actual_qty) qty FROM `tabStock Ledger Entry` WHERE is_cancelled=0 GROUP BY item_code,warehouse) s ON s.item_code=b.item_code AND s.warehouse=b.warehouse WHERE w.company=%s",t["company"],as_dict=True)
                assert stock_rows and all(Decimal(str(x.actual_qty))==Decimal(str(x.ledger_qty)) for x in stock_rows),"Bin differs from native stock ledger"
                completed=expected["cases"]["completed_service"]
                invoice=f.get_doc("Sales Invoice",completed["sales_invoice"])
                payment=f.get_doc("Payment Entry",completed["payment_entry"])
                assert invoice.docstatus==payment.docstatus==1 and not invoice.update_stock,"Missing submitted native finance documents"
                assert any(x.reference_name==invoice.name for x in payment.references),"Payment reference missing"
                assert not f.db.exists("Stock Ledger Entry",{"voucher_type":"Sales Invoice","voucher_no":invoice.name}),"Service invoice issued stock twice"
                assert 0<=Decimal(str(invoice.outstanding_amount))<=Decimal(str(invoice.grand_total)),"Invalid native outstanding"
                assert f.db.get_value("SHD Work Order",completed["work_order"],"status")=="Customer accepted","Completed work lacks customer acceptance"
                assert f.db.get_value("SHD Request",completed["request"],"status")=="Closed","Completed request not closed"
                for dt,names in (("Customer",expected["customers"]),("SHD Site",expected["sites"]),("SHD Equipment",expected["equipment"]),("SHD Agreement",expected["agreements"])):
                    assert all(f.db.exists(dt,n) for n in names),"Manifest resource missing: "+dt
                checks.append({"tenant":t["key"],"active":True,"requests":f.db.count("SHD Request"),"work_orders":f.db.count("SHD Work Order"),"equipment":f.db.count("SHD Equipment"),"gl_balanced":True,"stock_bins_reconciled":len(stock_rows),"native_payment_linked":True,"service_invoice_no_stock_issue":True,"invoices":invoices})
                for role,account in t["accounts"].items():
                    f.set_user(account["email"])
                    visible=f.get_list("SHD Request",pluck="name",limit_page_length=0)
                    if role.startswith("customer."):
                        index=0 if role.endswith("a") else 1
                        assert visible and all(f.db.get_value("SHD Request",n,"customer")==expected["customers"][index] for n in visible),"Customer scope violation"
                    f.set_user("Administrator")
            for role,account in t["accounts"].items():
                session=client.session(account["email"],base=t["url"].rstrip("/"),password=account["password"])
                result=session.get(t["url"].rstrip("/")+"/api/method/frappe.auth.get_logged_user",timeout=30)
                assert result.status_code==200 and result.json()["message"]==account["email"],"Role login failed"
                customer=role.startswith("customer.")
                module="portal_workspace" if customer else "staff_workspace"
                bootstrap=session.get(t["url"].rstrip("/")+"/api/method/smart_helpdesk."+module+".bootstrap",timeout=30)
                assert bootstrap.status_code==200,"Workspace bootstrap failed"
                boot=bootstrap.json()["message"]["data"]
                allowed=boot.get("can_access") if customer else boot.get("can_tech") if role=="tech" else boot.get("can_ops")
                assert allowed,"Role workspace is not enabled"
                session.headers["X-Frappe-CSRF-Token"]=boot["csrf_token"]
                method="requests" if customer else "records"
                payload={"offset":0,"limit":20} if customer else {"doctype":"SHD Work Order" if role=="tech" else "SHD Request","offset":0,"limit":20}
                listing=session.post(t["url"].rstrip("/")+"/api/method/smart_helpdesk."+module+"."+method,json=payload,timeout=30)
                assert listing.status_code==200 and listing.json()["message"]["data"]["items"],"Empty or failed role workspace"
                session.get(t["url"].rstrip("/")+"/api/method/logout",timeout=30)
            checks[-1]["named_account_logins"]=len(t["accounts"])
            checks[-1]["role_workspace_data"]=len(t["accounts"])
        # Cross-tenant SID cannot authenticate on another site's native session DB.
        if len(state["tenants"])>=2:
            a,b=state["tenants"][:2]
            acc=a["accounts"]["manager"]
            session=client.session(acc["email"],base=a["url"].rstrip("/"),password=acc["password"])
            sid=session.cookies.get("sid")
            foreign=client.session(base=b["url"].rstrip("/"))
            foreign.cookies.set("sid",sid)
            result=foreign.get(b["url"].rstrip("/")+"/api/method/frappe.auth.get_logged_user",timeout=30)
            assert result.status_code in {401,403},"Foreign tenant SID accepted"
            checks.append({"cross_tenant_session":"denied","http":result.status_code})
    finally:
        client.close()
    result={"success":True,"owner":OWNER,"layer":"native/HTTPS","checks":checks}
    atomic_json(root/"operator/showcase-verification.json",result)
    print(json.dumps(result,ensure_ascii=False,default=str,indent=2))


def preflight(root, marker, state):
    from smart_helpdesk.saas_demo import preflight as check_site
    result = []
    for t in state["tenants"]:
        with database(root, marker, "data", t["site_key"]) as f:
            result.append(check_site(t["key"]))
    if not result:
        result.append({"state":"no-tenants", "next":"Explicit setup/seed provisions AIS and BMS via P5"})
    print(json.dumps({"owner": OWNER, "runtime": str(root), "profiles": result}, ensure_ascii=False))


def access(root, marker, state, output):
    """Private human-readable handoff, never printed to the tool/chat."""
    control=json.loads((root/"operator/demo-credentials.json").read_text())
    lines=["# Tài khoản trình diễn Smart HelpDesk", "", "Dữ liệu tổng hợp, không phải tài khoản hoặc giao dịch của doanh nghiệp thật.", "",
           f"Console: https://{marker['control_site']}:{marker['control_port']}/console/",
           f"Platform Admin: {control['admin']}",f"Mật khẩu: {control['password']}", ""]
    for t in state["tenants"]:
        lines += ["## "+t["company"],"",t["url"],"", "| Vai trò | Họ tên | Email | Mật khẩu |", "|---|---|---|---|"]
        for role,account in t["accounts"].items():
            lines.append(f"| {role} | {account['name']} | {account['email']} | {account['password']} |")
        resource=next((json.loads(p.read_text()) for p in (root/"broker/resources").glob("*.json") if json.loads(p.read_text()).get("tenant_id")==t["tenant_id"]),None)
        if resource:
            secret=json.loads((root/"broker/secrets"/(resource["binding_id"]+".json")).read_text())
            lines.append(f"| Tenant Admin (ERP) | Quản trị doanh nghiệp | {t['owner_email']} | {secret['tenant_password']} |")
        lines += ["",f"Chủ doanh nghiệp trên Console: {t['owner_email']} / {t['owner_password']}",""]
    output=Path(output).resolve()
    if output.is_relative_to(REPO):
        raise ValueError("CREDENTIAL_EXPORT_MUST_BE_OUTSIDE_GIT")
    output.parent.mkdir(parents=True,exist_ok=True)
    output.write_text("\n".join(lines)+"\n",encoding="utf-8")
    output.chmod(0o600)
    os.chown(output,marker["operator_uid"],pwd.getpwuid(marker["operator_uid"]).pw_gid)
    print("Private login guide exported outside repository")


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("action",choices=("seed","verify","access","hosts","preflight"))
    p.add_argument("--runtime",type=Path,required=True)
    p.add_argument("--output",type=Path)
    args=p.parse_args()
    root,marker,path,state=load(args.runtime)
    try:
        if args.action=="seed": seed(root,marker,path,state)
        elif args.action=="verify": verify(root,marker,state)
        elif args.action=="hosts": hosts(marker)
        elif args.action=="preflight": preflight(root,marker,state)
        else: access(root,marker,state,args.output or root/"operator/showcase-logins.md")
    except Exception:
        import traceback
        (root/"operator/showcase-failure-private.txt").write_text(traceback.format_exc())
        print("Showcase operation failed; inspect operator/showcase-failure-private.txt locally",file=sys.stderr)
        sys.exit(1)
