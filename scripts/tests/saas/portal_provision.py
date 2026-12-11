"""Provision NEW P3-owned sites via the real P2 API. Never reset demo tenants."""
import argparse
import json
import os
import uuid
from datetime import datetime, timezone
from pathlib import Path
from platform_client import PlatformClient

p = argparse.ArgumentParser(); p.add_argument("--runtime", required=True); p.add_argument("--evidence", type=Path, required=True)
args = p.parse_args(); c = PlatformClient(args.runtime)
if os.geteuid() != 0: raise RuntimeError("Owned local operator required")
private = c.root / "operator/p3-fixtures.json"
rows = []; started = datetime.now(timezone.utc).isoformat()
if private.exists():
    previous = json.loads(private.read_text())
    if previous.get("owner") != "P3-customer-portal" or previous.get("tenants"):
        raise RuntimeError("P3 fixtures already reserved; inspect/recover rather than overwrite")
args.evidence.mkdir(parents=True, exist_ok=False)
state = {"owner": "P3-customer-portal", "baseline": "ba8bc7c", "synthetic": True, "tenants": []}
private.write_text(json.dumps(state, indent=2)); private.chmod(0o600)
def save(): private.write_text(json.dumps(state, indent=2))
def check(name, condition, actual):
    rows.append({"test_id": name, "status": "PASS" if condition else "FAIL", "expected": "Real P2 lifecycle succeeds for new P3-owned tenant", "actual": actual})
    print(name, rows[-1]["status"], flush=True)
    if not condition: raise AssertionError(name)
try:
    owner, admin = c.session("owner"), c.session("admin")
    _, boot, _ = c.rpc(owner, "bootstrap")
    check("P3-runtime-CP-session-CSRF", bool(owner.headers.get("X-Frappe-CSRF-Token")), {"origin": c.base})
    for key, display in (("alpha", "P3 An Phúc Synthetic"), ("beta", "P3 Bình Minh Synthetic")):
        slug = "p3-" + key + "-" + uuid.uuid4().hex[:6]
        code, result, error = c.rpc(owner, "request_tenant", {"payload": {"slug": slug, "display_name": display, "region": boot["region"], "profile": boot["profile"]}, "idempotency_key": str(uuid.uuid4())}, True)
        check("P3-register-" + key, code in (200, 201, 202), {"http": code, "error": error})
        entry = {"key": key, "slug": slug, "tenant_id": result["tenant_id"]}; state["tenants"].append(entry); save()
        code, op, error = c.action(admin, entry["tenant_id"], "confirm")
        check("P3-confirm-" + key, code == 202, {"http": code, "error": error})
        outcome = c.wait(admin, op["operation_id"])
        check("P3-provision-" + key, outcome["status"] == "Succeeded", outcome)
        tenant = c.tenant(admin, entry["tenant_id"])
        entry["site_key"] = tenant.get("binding", {}).get("site_key") if isinstance(tenant.get("binding"), dict) else None
        save()
        check("P3-pending-denies-" + key, tenant["lifecycle"] == "Ready" and tenant["license_state"] == "Pending" and not tenant["site_url"], {"lifecycle":tenant["lifecycle"],"license":tenant["license_state"],"url":tenant["site_url"]})
        code, op, error = c.action(admin, entry["tenant_id"], "activate", reference="P3 owned synthetic acceptance")
        check("P3-activate-" + key, code == 202, {"http": code, "error": error})
        check("P3-active-" + key, c.wait(admin, op["operation_id"])["status"] == "Succeeded", {})
        tenant = c.tenant(admin, entry["tenant_id"]); entry["url"] = tenant["site_url"]; entry["site_key"] = entry["url"].split("://")[1].split(":")[0]; save()
except Exception as error:
    rows.append({"test_id":"runner","status":"FAIL","expected":"Provision two new owned tenants","actual":type(error).__name__+": "+str(error)[:140]})
finally:
    c.close(); failed = any(r["status"] == "FAIL" for r in rows)
    (args.evidence / "result.json").write_text(json.dumps({"run_id":args.evidence.name,"started_at":started,"finished_at":datetime.now(timezone.utc).isoformat(),"task_ids":["P3-fixtures","P2-regression"],"code_ref":{"sha":"ba8bc7c","branch":"saas","dirty":True,"artifact":"P3 source manifest at closeout"},"layer":"native/http","environment":{"control_origin":c.base},"commands":[{"command":"portal_provision.py","exit_code":int(failed)}],"results":rows,"limitations":["New owned sites only; fixtures seeded separately"],"overall_status":"FAIL" if failed else "PASS"},ensure_ascii=False,indent=2)+"\n")
    (args.evidence / "timeline.json").write_text(json.dumps(c.timeline,indent=2)+"\n")
raise SystemExit(int(failed))
