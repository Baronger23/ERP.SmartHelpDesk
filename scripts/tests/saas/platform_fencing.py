"""Real MariaDB RR takeover and executor negatives; no ERP side effects fabricated."""
import argparse
import importlib.util
import json
import os
import secrets
import socket
import subprocess
import sys
import time
import uuid
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO / "infra/provisioning-executor"))
from localio import owned

parser = argparse.ArgumentParser()
parser.add_argument("--runtime", required=True)
parser.add_argument("--tenant", required=True)
parser.add_argument("--evidence", type=Path)
parser.add_argument("--successor")
args = parser.parse_args()
root, marker = owned(args.runtime)
if os.geteuid() != 0 or not marker.get("synthetic"): raise RuntimeError("Synthetic operator required")
import frappe
os.chdir(root / "control/sites")
os.environ["FRAPPE_BENCH_ROOT"] = str(root / "control")
frappe.init(marker["control_site"], sites_path="."); frappe.connect()
from shd_platform.jobs import claim, signature, finish_step, complete, fail
from shd_platform.service import lifecycle, audit, db_now
from shd_platform.security import command_mode

if args.successor:
    frappe.set_user("worker@p2.example.invalid")
    with command_mode():
        frappe.db.sql("UPDATE `tabPlatform Provisioning Job` SET lease_until=UTC_TIMESTAMP(6)-INTERVAL 1 SECOND WHERE name=%s", args.successor)
        audit("synthetic_takeover", args.tenant, args.successor, reason="Actual second-connection fencing acceptance")
        frappe.db.commit()
    acquired = claim()
    if not acquired or acquired[0] != args.successor: raise RuntimeError("Unexpected successor claim")
    print(json.dumps({"operation_id": acquired[0], "fence": acquired[1]}))
    frappe.destroy(); raise SystemExit(0)

if (root / "provisioning-worker.pid").exists():
    pid = (root / "provisioning-worker.pid").read_text().strip()
    if pid and Path(f"/proc/{pid}/cwd").exists(): raise RuntimeError("Stop the owned provisioning worker first")
args.evidence.mkdir(parents=True, exist_ok=False)
results = []
operation_id = None

def check(name, condition, actual):
    results.append({"test_id": name, "status": "PASS" if condition else "FAIL", "actual": actual})
    print(name, results[-1]["status"], flush=True)
    if not condition: raise AssertionError(name)

try:
    if frappe.db.exists("Platform Provisioning Job", {"status": ["in", ["Queued", "Running"]]}):
        raise RuntimeError("Another operation is active; do not interfere")
    frappe.set_user("admin@p2.example.invalid")
    tenant = frappe.get_doc("Platform Tenant", args.tenant)
    response, status = lifecycle({"tenant_id": tenant.name, "kind": "renew", "expected_version": tenant.version,
        "reason": "Synthetic fencing verification; no commercial period or payment change"}, str(uuid.uuid4()))
    frappe.db.commit()
    operation_id = response["operation_id"]
    frappe.set_user("worker@p2.example.invalid")
    acquired = claim()
    check("P2-fence-initial-real-claim", acquired[0] == operation_id, {"operation_id": operation_id, "fence": acquired[1]})
    old_fence = acquired[1]
    old = frappe.get_doc("Platform Provisioning Job", operation_id)  # Establish RR snapshot.
    child = subprocess.run([sys.executable, __file__, "--runtime", str(root), "--tenant", args.tenant,
        "--successor", operation_id], cwd=root / "control/sites", capture_output=True, text=True, timeout=30)
    if child.returncode: raise RuntimeError("Successor subprocess failed")
    successor = json.loads(child.stdout.strip().splitlines()[-1])
    stale_snapshot = frappe.get_doc("Platform Provisioning Job", operation_id)
    check("P2-fence-real-rr-stale-view", stale_snapshot.fence == old_fence and successor["fence"] > old_fence,
        {"old_snapshot": stale_snapshot.fence, "successor": successor["fence"]})
    for name, fn in (("receipt", lambda: finish_step(operation_id, old_fence, "verify", {})),
                     ("complete", lambda: complete(operation_id, old_fence)),
                     ("failure", lambda: fail(operation_id, old_fence, "SYNTHETIC_STALE_FAILURE"))):
        rejected = False
        try: fn()
        except RuntimeError as error: rejected = str(error) == "STALE_FENCE"
        finally: frappe.db.rollback()
        check("P2-stale-" + name + "-rejected", rejected, {"rejected": rejected})
    spec = importlib.util.spec_from_file_location("shd_test_executor", REPO / "infra/provisioning-executor/server.py")
    module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
    request = {"operation_id": operation_id, "fence": successor["fence"], "verb": "verify",
        "audience": "shd-platform-executor-v1", "expires_at": int(time.time()) + 120, "nonce": secrets.token_hex(16)}
    module.validate_job(root, marker, request)
    check("P2-current-executor-binding-positive", True, {"fence": successor["fence"]})
    binding = frappe.db.get_value("Platform Tenant", args.tenant, "binding")
    frappe.db.sql("UPDATE `tabPlatform Site Binding` SET pool='foreign-synthetic-pool' WHERE name=%s", binding)
    rejected = False
    try: module.validate_job(root, marker, request)
    except RuntimeError as error: rejected = str(error) == "OWNERSHIP_MISMATCH"
    finally: frappe.db.rollback()
    check("P2-mismatched-pool-rejected", rejected, {"rejected": rejected, "mutation_rolled_back": True})
    frappe.db.sql("UPDATE `tabPlatform Provisioning Job` SET generation=generation+1 WHERE name=%s", operation_id)
    rejected = False
    try: module.validate_job(root, marker, request)
    except RuntimeError as error: rejected = str(error) == "OWNERSHIP_MISMATCH"
    finally: frappe.db.rollback()
    check("P2-mismatched-generation-rejected", rejected, {"rejected": rejected, "mutation_rolled_back": True})
    key = (root / "worker/executor.key").read_bytes()
    probes = [("signature", dict(request), False), ("stale-fence", {**request,"fence":old_fence}, True),
              ("expired", {**request,"expires_at":0}, True), ("audience", {**request,"audience":"foreign"}, True),
              ("arbitrary-command", {**request,"command":"not-allowlisted"}, True)]
    for name, body, signed in probes:
        with socket.socket(socket.AF_UNIX) as client:
            client.settimeout(10); client.connect(str(root / "broker/executor.sock"))
            client.sendall(json.dumps({"payload": body, "signature": signature(key,body) if signed else "0"*64}).encode()+b"\n")
            envelope = json.loads(client.makefile("rb").readline(65537))
        data = envelope["payload"]
        expected = "STALE_FENCE" if name == "stale-fence" else "INVALID_EXECUTOR_REQUEST"
        verified = envelope["signature"] == signature(key,data)
        check("P2-executor-wire-" + name, verified and not data["ok"] and data["error_code"] == expected,
            {"error_code": data.get("error_code"), "response_signature_verified": verified})
except Exception as error:
    results.append({"test_id":"runner","status":"FAIL","actual":type(error).__name__+":"+str(error)[:200]})
finally:
    frappe.db.rollback()
    if operation_id:
        with command_mode():
            frappe.db.sql("UPDATE `tabPlatform Provisioning Job` SET lease_until=UTC_TIMESTAMP(6)-INTERVAL 1 SECOND WHERE name=%s AND status='Running'",operation_id)
            audit("synthetic_fencing_drill_finished",args.tenant,operation_id,reason="Release the real successor lease for normal recovery")
            frappe.db.commit()
    frappe.destroy()
    report={"run_id":args.evidence.name,"task_ids":["P2-T2","P2-T3"],"layer":"native-mariadb-rr/internal-unix-rpc",
        "environment":{"control_site":marker["control_site"]},"operation_id":operation_id,
        "commands":[{"command":"platform_fencing.py","exit_code":int(any(x['status']=='FAIL' for x in results))}],
        "results":results,"limitations":["Synthetic audited lease shortening; real separate DB connection and real executor wire."],
        "overall_status":"FAIL" if any(x['status']=='FAIL' for x in results) else "PASS"}
    (args.evidence/'result.json').write_text(json.dumps(report,indent=2)+"\n")
raise SystemExit(report['commands'][0]['exit_code'])
