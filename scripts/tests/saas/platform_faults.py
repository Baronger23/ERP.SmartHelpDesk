"""Owned synthetic process-crash recovery and explicit data adoption over real RPC."""
import argparse
import json
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path
from platform_client import PlatformClient

parser = argparse.ArgumentParser()
parser.add_argument("--runtime", type=Path, required=True)
parser.add_argument("--fixture", type=Path, required=True)
parser.add_argument("--mode", choices=("crashes", "adoption"), required=True)
parser.add_argument("--evidence", type=Path, required=True)
args = parser.parse_args()
args.evidence.mkdir(parents=True, exist_ok=False)
c = PlatformClient(args.runtime)
fixture = json.loads(args.fixture.read_text(encoding="utf-8"))
results, crashes = [], []
repo = c.marker["repo"]

def native(action, payload=None):
    command = ["wsl", "-d", "Ubuntu", "-u", "root", "--", c.marker["source_bench"] + "/env/bin/python",
        repo + "/scripts/tests/saas/platform_test_control.py", action, "--runtime", c.marker["root"]]
    child = subprocess.run(command, input=json.dumps(payload or {}).encode(), capture_output=True, timeout=70)
    if child.returncode:
        Path(r"C:\Users\ACER\.codex\tmp\shd-p2-native-last-private.txt").write_bytes(child.stdout + child.stderr)
        raise RuntimeError("SYNTHETIC_OPERATOR_ACTION_FAILED:" + action)
    output = child.stdout.decode("utf-8").strip()
    return json.loads(output) if output else None

def start():
    child = subprocess.run(["wsl", "-d", "Ubuntu", "-u", "root", "--", "/usr/bin/python3", repo + "/infra/deploy/platform_local.py",
        "start", "--run-id", c.marker["run_id"], "--runtime", c.marker["root"]], capture_output=True, timeout=70)
    if child.returncode: raise RuntimeError("SYNTHETIC_START_FAILED")

def check(name, condition, actual):
    results.append({"test_id": name, "status": "PASS" if condition else "FAIL", "actual": actual})
    print(name, results[-1]["status"], flush=True)
    if not condition: raise AssertionError(name)

def worker_alive():
    pid = (args.runtime / "provisioning-worker.pid").read_text().strip()
    status = Path(r"\\wsl.localhost\Ubuntu\proc") / pid / "stat"
    try: state = status.read_text().split(") ", 1)[1][0]
    except FileNotFoundError: return False
    return state != "Z"

def wait_crashes(admin, operation_id, expected, on_crash=None):
    deadline = time.monotonic() + 1500
    last = None
    while time.monotonic() < deadline:
        status, operation, error = c.rpc(admin, "get_operation", {"operation_id": operation_id})
        if status != 200: raise RuntimeError("POLL_FAILED")
        current = [operation["status"], operation["step"], operation["attempts"], operation["error_code"]]
        if current != last:
            c.timeline.append({"at": datetime.now(timezone.utc).isoformat(), "operation_id": operation_id, "state": current})
            print("OPERATION", current, flush=True); last = current
        if operation["status"] in {"Succeeded", "Failed", "ManualReview"}: return operation
        if operation["status"] == "Running" and not worker_alive():
            crashed_step = operation["step"]
            check("P2-crash-before-receipt-" + operation_id[:8] + "-" + crashed_step,
                crashed_step in expected and crashed_step not in operation["completed_steps"], operation)
            crashes.append({"operation_id": operation_id, "step": crashed_step, "attempt": operation["attempts"]})
            if on_crash: on_crash(crashed_step)
            native("lease", {"operation_id": operation_id})
            start()
        time.sleep(1)
    raise RuntimeError("CRASH_RECOVERY_TIMEOUT")

def action(admin, tenant_id, kind, **extra):
    status, data, error = c.action(admin, tenant_id, kind, **extra)
    check("P2-accepted-" + kind + "-" + str(len(results)), status == 202, {"http": status, "error": error})
    return data["operation_id"]

try:
    admin = c.session("admin")
    tenant_id = fixture["tenant_id"]
    tenant = c.tenant(admin, tenant_id)
    check("P2-owned-pending-fixture", tenant["lifecycle"] == "Requested", tenant)
    steps = ["allocate", "install", "bootstrap", "verify"] if args.mode == "crashes" else ["bootstrap"]
    native("fault", {"crash_worker_after_steps": steps})
    operation_id = action(admin, tenant_id, "confirm")
    def existing_data(step):
        if args.mode == "adoption" and step == "bootstrap":
            created = native("customer", {"tenant_id": tenant_id})
            check("P2-adoption-existing-data-created", created["count"] == 1, created)
    operation = wait_crashes(admin, operation_id, steps, existing_data)
    if args.mode == "crashes":
        check("P2-all-provision-crashes-recovered", operation["status"] == "Succeeded" and len(crashes) == 4, {"operation": operation, "crashes": crashes})
    else:
        check("P2-unexpected-data-quarantined", operation["status"] == "ManualReview" and operation["error_code"] == "UNEXPECTED_BOOTSTRAP_DATA", operation)
        tenant = c.tenant(admin, tenant_id)
        check("P2-no-auto-delete-or-activation", tenant["provisioning_state"] == "ManualReview" and tenant["site_url"] is None, tenant)
        inspected = c.wait(admin, action(admin, tenant_id, "inspect"))
        check("P2-readonly-adoption-inspection", inspected["status"] == "Succeeded" and inspected["inspection"]["business_counts"]["Customer"] == 1, inspected)
        original_hash = inspected["inspection"]["snapshot_hash"]
        status, _, error = c.action(admin, tenant_id, "adopt", adoption_hash="0" * 64)
        check("P2-adoption-requires-reviewed-hash", status == 409 and error["code"] == "ADOPTION_REVIEW_REQUIRED", {"http": status, "error": error})
        native("customer", {"tenant_id": tenant_id, "suffix": "b"})
        changed = c.wait(admin, action(admin, tenant_id, "adopt", adoption_hash=original_hash))
        check("P2-adoption-detects-data-change", changed["status"] == "ManualReview" and changed["error_code"] == "ADOPTION_SNAPSHOT_CHANGED", changed)
        inspected = c.wait(admin, action(admin, tenant_id, "inspect"))
        check("P2-adoption-reinspection", inspected["status"] == "Succeeded" and inspected["inspection"]["business_counts"]["Customer"] == 2 and inspected["inspection"]["snapshot_hash"] != original_hash, inspected)
        adopted = c.wait(admin, action(admin, tenant_id, "adopt", adoption_hash=inspected["inspection"]["snapshot_hash"]))
        check("P2-explicit-adoption-ready", adopted["status"] == "Succeeded", adopted)
    ready = c.tenant(admin, tenant_id)
    check("P2-recovered-site-still-pending-license", ready["lifecycle"] == "Ready" and ready["license_state"] == "Pending" and ready["site_url"] is None, ready)
    if args.mode == "crashes":
        native("fault", {"crash_worker_after_steps": ["publish", "enable"]})
        active = wait_crashes(admin, action(admin, tenant_id, "activate"), ["publish", "enable"])
        check("P2-activation-crashes-recovered", active["status"] == "Succeeded" and len(crashes) == 6, active)
        native("fault", {"crash_worker_after_steps": ["disable"]})
        suspended = wait_crashes(admin, action(admin, tenant_id, "suspend"), ["disable"])
        check("P2-suspend-crash-recovered", suspended["status"] == "Succeeded", suspended)
        native("fault", {"fail_before": "verify"})
        resumed = c.wait(admin, action(admin, tenant_id, "resume"))
        check("P2-transient-retry-resume", resumed["status"] == "Succeeded" and resumed["attempts"] == 2, resumed)
    else:
        native("fault", {})
        activated = c.wait(admin, action(admin, tenant_id, "activate"))
        check("P2-adopted-data-manual-activation", activated["status"] == "Succeeded", activated)
    final = c.tenant(admin, tenant_id)
    check("P2-active-after-recovery", final["lifecycle"] == "Active" and final["license_state"] == "Active" and bool(final["site_url"]), final)
    summary = native("summary")
    (args.evidence / "native-summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    (args.evidence / "fixture.json").write_text(json.dumps({"tenant_id": tenant_id, "slug": final["slug"]}, indent=2) + "\n", encoding="utf-8")
except Exception as error:
    results.append({"test_id": "runner", "status": "FAIL", "actual": type(error).__name__ + ": " + str(error)[:240]})
finally:
    c.close()
    (args.evidence / "timeline.json").write_text(json.dumps(c.timeline, indent=2) + "\n", encoding="utf-8")
    report = {"run_id": args.evidence.name, "finished_at": datetime.now(timezone.utc).isoformat(), "task_ids": ["P2-T2", "P2-T3", "P2-T4"],
        "layer": "native-process-crash/https/recovery", "environment": {"control_site": c.marker["control_site"], "mode": args.mode},
        "commands": [{"command": "platform_faults.py --mode " + args.mode, "exit_code": int(any(r["status"] == "FAIL" for r in results))}],
        "results": results, "limitations": ["Synthetic lease shortening is audited; the worker process really exits between the effect and its Control DB receipt."],
        "overall_status": "FAIL" if any(r["status"] == "FAIL" for r in results) else "PASS"}
    (args.evidence / "result.json").write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
raise SystemExit(report["commands"][0]["exit_code"])
