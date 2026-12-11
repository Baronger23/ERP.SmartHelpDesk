"""Real P4 revocation, files, ingress, independent flags and lifecycle checks."""
import argparse
import base64
import hashlib
import json
import os
import secrets
import sys
import uuid
from pathlib import Path
from workspace_common import WorkspaceClient, Evidence

p = argparse.ArgumentParser()
p.add_argument("--runtime", required=True)
p.add_argument("--evidence", required=True, type=Path)
args = p.parse_args()
c = WorkspaceClient(args.runtime)
state = c.fixtures()
if os.geteuid() != 0 or not c.marker.get("synthetic"):
    raise RuntimeError("Owned root synthetic setup required")
e = Evidence(args.evidence, ["P4-T3", "R-SEC", "P1-admission-regression"], "native-http",
             {"runtime": str(c.root), "sites": [x["site_key"] for x in state["tenants"]]})
persona = "security-"+hashlib.sha256(args.evidence.name.encode()).hexdigest()[:8]
private = c.root / "operator/p4-fixtures.json"
casepath = c.root / "operator" / (args.evidence.name+".json")
cases = json.loads(casepath.read_text()) if casepath.exists() else {}
flags, suspended, error = [], [], None
admin = None


def save():
    casepath.write_text(json.dumps(cases, indent=2)+"\n")
    casepath.chmod(0o600)


def check(name, condition, expected, actual):
    e.check(name, condition, expected, actual)


def boot(session, tenant):
    r = session.get(tenant["url"]+"/api/method/smart_helpdesk.staff_workspace.bootstrap", timeout=30)
    return r, r.json().get("message", {}).get("data", {}) if r.headers.get("Content-Type", "").startswith("application/json") else {}


def action(t, kind):
    code, data, err = c.action(admin, t["tenant_id"], kind, reason="P4 owned local isolation drill")
    if code != 202:
        raise RuntimeError("LIFECYCLE_"+kind+":"+str(code))
    outcome = c.wait(admin, data["operation_id"], timeout=180)
    if outcome["status"] != "Succeeded":
        raise RuntimeError("LIFECYCLE_FAILED:"+kind)


try:
    # Fresh dedicated actors avoid undoing revoked history or modifying demo roles.
    import frappe
    from smart_helpdesk.api import execute
    from frappe.utils.password import update_password
    for t in state["tenants"]:
        if persona in t["accounts"]:
            continue
        os.chdir(c.root / "data/sites")
        frappe.cache = None
        frappe.client_cache = None
        frappe.init(t["site_key"], sites_path=".")
        frappe.connect()
        frappe.set_user("Administrator")
        email, password = persona+"@p4.example.invalid", secrets.token_urlsafe(24)
        frappe.get_doc({"doctype": "User", "email": email, "first_name": "P4 Security Synthetic",
                        "user_type": "System User", "send_welcome_email": 0,
                        "roles": [{"role": "AIS Dispatcher"}]}).insert()
        update_password(email, password)
        frappe.defaults.set_user_default("Company", t["company"], email)
        a = t["scopes"][0]
        grant = execute("register", {"record_type": "SHD Access Grant", "values": {
            **{k: a[k] for k in ("company", "customer", "site")}, "user": email,
            "resource_type": "All", "actions": "read,operate"}}, "p4-security-fixture-"+uuid.uuid4().hex)["name"]
        frappe.db.commit()
        t["accounts"][persona] = {"email": email, "password": password}
        t.setdefault("security_grants", {})[persona] = grant
        private.write_text(json.dumps(state, ensure_ascii=False, indent=2)+"\n")
        private.chmod(0o600)
        frappe.destroy()
        frappe.cache = None
        frappe.client_cache = None
    c.operator("reload", {})
    sessions = {t["key"]: c.tenant_session(t, persona) for t in state["tenants"]}
    files = {}
    race = json.loads((c.root / "operator/p4-http-state.json").read_text())
    for t in state["tenants"]:
        key, s = t["key"], sessions[t["key"]]
        manager = c.tenant_session(t, "manager")
        a = t["scopes"][0]
        for who, home in (("dispatcher", "ops"), ("manager", "ops"), ("warehouse", "ops"),
                          ("purchasing", "ops"), ("accountant", "ops"), ("reviewer", "ops"),
                          ("fieldtech", "tech"), ("approver", "portal")):
            account = t["accounts"][who]
            login = c.session(base=t["url"]).post(t["url"]+"/api/method/login",
                data={"usr": account["email"], "pwd": account["password"]}, timeout=30)
            check(key+"-landing-"+who, login.status_code == 200 and login.json().get("home_page") == home,
                  "Native login selects the authorized surface", {"http": login.status_code, "home_page": login.json().get("home_page")})
        r, b = boot(s, t)
        check(key+"-public-brand", r.status_code == 200 and b.get("tenant_label") == t["company"],
              "Explicit site branding, no first-Company inference", {"tenant_label": b.get("tenant_label")})
        r = s.get(t["url"]+"/api/method/smart_helpdesk.staff_workspace.records",
                  params={"doctype": "SHD Request"}, timeout=30)
        check(key+"-read-post-only", r.status_code in (403, 405), "POST-only projection rejects GET", {"http": r.status_code})
        headers = dict(s.headers)
        s.headers["Origin"] = state["tenants"][1 if key == "alpha" else 0]["url"]
        r, _, _ = c.read(s, t, "records", {"doctype": "SHD Request"})
        check(key+"-foreign-origin-no-cors", r.status_code == 200 and not r.headers.get("Access-Control-Allow-Origin"), "Valid native CSRF token is accepted by Frappe; foreign origins receive no CORS read permission", {"http": r.status_code, "access_control_allow_origin": r.headers.get("Access-Control-Allow-Origin")})
        s.headers.clear()
        s.headers.update(headers)
        token = s.headers.pop("X-Frappe-CSRF-Token")
        r, _, _ = c.read(s, t, "records", {"doctype": "SHD Request"})
        check(key+"-csrf-required", r.status_code in (400, 403), "Native POST requires CSRF", {"http": r.status_code})
        s.headers["X-Frappe-CSRF-Token"] = token
        for query_command in ("available_stock", "search_knowledge"):
            r, _, _ = c.read(s, t, "command_outcome", {"command": query_command, "idempotency_key": "p4-no-read-receipt"})
            check(key+"-no-query-receipt-"+query_command, r.status_code == 403,
                  "Read-style legacy commands are outside the new mutation receipt reader", {"http": r.status_code})
        # Assigned race WO was produced by real concurrent HTTP commands.
        winner = next(x for x in race[key+":race-scoped-dispatch"]["result"] if x["http"] == 200)
        wo = race[key+":work-"+str(winner["index"])]["result"]["name"]
        technician = c.tenant_session(t, "racefieldtech")
        payload = {"attached_to_doctype": "SHD Work Order", "attached_to_name": wo, "is_private": 1,
                   "file_name": "p4-shared-evidence.txt",
                   "content_base64": base64.b64encode(("P4 "+key+" isolated synthetic evidence").encode()).decode()}
        case = cases.setdefault(key, {})
        if case.get("file_attempted") and "file" not in case:
            raise RuntimeError("UNKNOWN_UPLOAD_REQUIRES_INSPECTION")
        if "file" not in case:
            case["file_attempted"] = True
            save()
            r = technician.post(t["url"]+"/api/method/smart_helpdesk.service_queries.upload_evidence", json=payload, timeout=40)
            check(key+"-private-upload", r.status_code == 200, "Assigned technician attaches private synthetic evidence", {"http": r.status_code})
            case["file"] = r.json()["message"]["data"]["file"]
            save()
        files[key] = case["file"]
        r = technician.get(t["url"]+files[key]["file_url"], timeout=30)
        check(key+"-private-own-bytes", r.status_code == 200 and r.content == ("P4 "+key+" isolated synthetic evidence").encode(),
              "Same filename resolves only this tenant's file content", {"http": r.status_code, "cache_control": r.headers.get("Cache-Control")})
        other = c.tenant_session(t, "othertech")
        r = other.get(t["url"]+files[key]["file_url"], timeout=30)
        check(key+"-private-foreign-assignment", r.status_code in (403, 404), "Other technician/customer scope cannot download", {"http": r.status_code})
        r = other.post(t["url"]+"/api/method/smart_helpdesk.service_queries.upload_evidence", json=payload, timeout=30)
        check(key+"-upload-foreign-assignment", r.status_code == 403, "Unauthorized assignment cannot upload", {"http": r.status_code})
        public = {**payload, "is_private": 0}
        r = technician.post(t["url"]+"/api/method/smart_helpdesk.service_queries.upload_evidence", json=public, timeout=30)
        check(key+"-public-upload-denied", r.status_code in (400, 417), "Evidence cannot be made public", {"http": r.status_code})
        # Role revocation and native session revocation use the dedicated actor only.
        c.operator("role", {"tenant": key, "persona": persona, "enabled": False})
        s = c.tenant_session(t, persona)  # Native User.save may clear previous sessions.
        r, b = boot(s, t)
        check(key+"-role-revoke-bootstrap", r.status_code == 200 and not b.get("can_ops"),
              "Capability disappears after native role removal", {"http": r.status_code, "can_ops": b.get("can_ops")})
        r, _, _ = c.read(s, t, "records", {"doctype": "SHD Request"})
        check(key+"-role-revoke-direct", r.status_code == 403, "Direct read rejects revoked role", {"http": r.status_code})
        c.operator("role", {"tenant": key, "persona": persona, "enabled": True})
        s = c.tenant_session(t, persona)
        r, b = boot(s, t)
        check(key+"-role-restore", r.status_code == 200 and b.get("can_ops"), "Dedicated actor role restored natively", {"http": r.status_code})
        c.operator("session", {"tenant": key, "persona": persona})
        r, b = boot(s, t)
        check(key+"-session-revoked", r.status_code == 200 and b.get("user") is None,
              "Old native SID becomes Guest immediately", {"http": r.status_code, "user": b.get("user")})
        r, _, _ = c.read(s, t, "records", {"doctype": "SHD Request"})
        check(key+"-session-revoked-direct", r.status_code in (401, 403), "Revoked SID cannot query data", {"http": r.status_code})
        s = c.tenant_session(t, persona)
        if "intake" not in case:
            at = s.get(t["url"]+"/api/method/smart_helpdesk.staff_workspace.bootstrap", timeout=30).json()["message"]["observed_at"]
            case["intake"] = {"key": "p4-security-intake-stable", "payload": {
                **{k: a[k] for k in ("company", "customer", "site")}, "equipment": a["equipment"],
                "subject": "P4 "+key+" grant revocation synthetic", "reported_at": at, "received_at": at}}
            save()
        intent = case["intake"]
        if "result" not in intent:
            r, result, _ = c.command(s, t, "receive_request", intent["payload"], intent["key"])
            check(key+"-pre-revoke-intake", r.status_code == 200, "Dedicated actor commits a scoped request", {"http": r.status_code, "result": result})
            intent["result"] = result
            save()
        _, before_grant_boot = boot(s, t)
        grant = t["security_grants"][persona]
        if not case.get("grant_revoked"):
            r, _, _ = c.command(manager, t, "revoke", {"record_type": "SHD Access Grant", "name": grant,
                                                     "reason": "P4 dedicated grant revocation test"})
            check(key+"-grant-revoke", r.status_code == 200, "Manager revokes through existing audited command", {"http": r.status_code, "grant": grant})
            case["grant_revoked"] = True
            save()
        _, after_grant_boot = boot(s, t)
        check(key+"-grant-epoch", before_grant_boot["authority_epoch"] != after_grant_boot["authority_epoch"], "Client route epoch changes after grant revocation without exposing raw grants", {"changed": before_grant_boot["authority_epoch"] != after_grant_boot["authority_epoch"]})
        for method, body in (("record", {"doctype": "SHD Request", "name": intent["result"]["name"]}),
                             ("timeline", {"doctype": "SHD Request", "name": intent["result"]["name"]}),
                             ("command_outcome", {"command": "receive_request", "idempotency_key": intent["key"]})):
            r, _, _ = c.read(s, t, method, body)
            check(key+"-grant-revoke-"+method, r.status_code == 403, "Current grant checked after earlier authorized read/write", {"http": r.status_code})
        r, _, _ = c.command(s, t, "receive_request", intent["payload"], intent["key"])
        check(key+"-grant-revoke-replay", r.status_code == 403, "Replay cannot use revoked saved scope", {"http": r.status_code})
        # Independent surface flags; receipts remain available and ERP/Portal survive.
        for surface, other_surface in (("operations", "tech"), ("technician", "ops")):
            c.operator("flag", {"tenant": key, "surface": surface, "enabled": False})
            flags.append((t, surface))
            r = manager.get(t["url"]+("/ops/" if surface == "operations" else "/tech/"), timeout=30)
            check(key+"-"+surface+"-flag-off", r.status_code == 403, "Disabled surface is not served", {"http": r.status_code})
            r = manager.get(t["url"]+"/"+other_surface+"/", timeout=30)
            check(key+"-"+surface+"-other-surface", r.status_code == 200, "Other P4 surface remains enabled", {"http": r.status_code})
            r, outcome, _ = c.read(manager, t, "command_outcome", {"command": "assign", "idempotency_key": "p4-unknown-flag-receipt"})
            check(key+"-"+surface+"-receipt-off", r.status_code == 200 and outcome["data"]["status"] == "Unknown",
                  "Receipt reader remains available under current authority", {"http": r.status_code, "status": outcome["data"]["status"] if outcome else None})
            for path in ("/portal/", "/shd_work", "/desk/"):
                r = manager.get(t["url"]+path, timeout=30)
                check(key+"-"+surface+"-continuity-"+path, r.status_code == 200, "Portal/legacy/Desk preserved", {"http": r.status_code})
            c.operator("flag", {"tenant": key, "surface": surface, "enabled": True})
            flags.remove((t, surface))
    # Cross-tenant SID and repeated private filename prove host/DB isolation.
    alpha, beta = state["tenants"]
    alpha_session = c.tenant_session(alpha, "manager")
    foreign = c.session(base=beta["url"])
    foreign.headers["Cookie"] = "sid="+alpha_session.cookies.get("sid")
    r, b = boot(foreign, beta)
    check("foreign-sid-is-guest", r.status_code == 200 and not b.get("user"), "Alpha SID is not a Beta native session", {"http": r.status_code, "user": b.get("user")})
    r = foreign.get(beta["url"]+files["beta"]["file_url"], timeout=30)
    check("foreign-sid-private-denied", r.status_code in (403, 404), "Foreign SID cannot download repeated filename", {"http": r.status_code})
    admin = c.session("admin")
    cstatus, _, _ = c.rpc(alpha_session, "list_tenants")
    check("tenant-sid-no-control-realm", cstatus in (401, 403), "Tenant session has no Control Plane identity", {"http": cstatus})
    beta_session = c.tenant_session(beta, "manager")
    suspended.append(beta)
    action(beta, "suspend")
    for path in ("/ops/", "/ops/dispatch", "/tech/", "/tech/work/"+wo,
                 "/api/method/smart_helpdesk.staff_workspace.bootstrap", files["beta"]["file_url"]):
        r = beta_session.get(beta["url"]+path, timeout=30)
        check("suspended-"+path, r.status_code == 403, "Admission denies UI, API and private files", {"http": r.status_code})
    r = alpha_session.get(alpha["url"]+"/ops/", timeout=30)
    check("alpha-continuity-during-beta-suspend", r.status_code == 200, "Other tenant remains online", {"http": r.status_code})
    action(beta, "resume")
    suspended.remove(beta)
    r, b = boot(beta_session, beta)
    check("resume-revokes-old-session", r.status_code == 200 and not b.get("user"),
          "Resume requires fresh native authentication", {"http": r.status_code, "user": b.get("user")})
    beta_session = c.tenant_session(beta, "manager")
    r = beta_session.get(beta["url"]+"/tech/", timeout=30)
    check("resume-fresh-session", r.status_code == 200, "Fresh login regains admitted surface", {"http": r.status_code})
    r = admin.get(c.base+"/console/", timeout=30)
    check("console-continuity", r.status_code == 200 and 'type="module"' in r.text, "P2 Console remains available", {"http": r.status_code})
except Exception as exc:
    error = exc
finally:
    for t, surface in flags:
        try:
            c.operator("flag", {"tenant": t["key"], "surface": surface, "enabled": True})
        except Exception:
            e.data["results"].append({"test_id": "restore-flag", "status": "FAIL", "actual": "Owned operator recovery required"})
    for t in suspended:
        try:
            action(t, "resume")
        except Exception:
            e.data["results"].append({"test_id": "restore-admission", "status": "FAIL", "actual": "Owned operator recovery required"})
    save()
    e.finish("workspace_security.py --runtime <owned> --evidence "+str(args.evidence), error,
             ["Fresh dedicated synthetic security actors retain revoked grant history. Native ERP permissions for untagged documents require their own profile; this run does not claim generic CRUD isolation from SHD grants alone. No paid provider, bank transfer or gateway."])
print("DONE", e.data["overall_status"], flush=True)
raise SystemExit(int(error is not None))
