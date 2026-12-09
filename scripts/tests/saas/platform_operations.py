"""Real owned-pool outage, ingress rollback, admission and expiry acceptance."""
import argparse
import json
import secrets
import subprocess
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from platform_client import PlatformClient

parser = argparse.ArgumentParser()
parser.add_argument("--runtime", type=Path, required=True)
parser.add_argument("--tenant", required=True)
parser.add_argument("--continuity", required=True)
parser.add_argument("--evidence", type=Path, required=True)
parser.add_argument("--mode", choices=("registry", "registry-review", "admission"), required=True)
args = parser.parse_args()
args.evidence.mkdir(parents=True, exist_ok=False)
c = PlatformClient(args.runtime)
results = []
registry_dirty = False

class BatchComplete(Exception):
    pass


def check(name, condition, actual):
    results.append({"test_id": name, "status": "PASS" if condition else "FAIL", "actual": actual})
    print(name, results[-1]["status"], flush=True)
    if not condition: raise AssertionError(name)


def native(action, payload=None):
    p = subprocess.run(["wsl", "-d", "Ubuntu", "-u", "root", "--", c.marker["source_bench"] + "/env/bin/python",
        c.marker["repo"] + "/scripts/tests/saas/platform_test_control.py", action, "--runtime", c.marker["root"]],
        input=json.dumps(payload or {}).encode(), capture_output=True, timeout=70)
    if p.returncode:
        Path(r"C:\Users\ACER\.codex\tmp\shd-p2-operations-private.txt").write_bytes(p.stdout + p.stderr)
        raise RuntimeError("OPERATOR_ACTION_FAILED:" + action)
    return json.loads(p.stdout) if p.stdout.strip() else None


def start():
    p = subprocess.run(["wsl", "-d", "Ubuntu", "-u", "root", "--", "/usr/bin/python3",
        c.marker["repo"] + "/infra/deploy/platform_local.py", "start", "--run-id", c.marker["run_id"],
        "--runtime", c.marker["root"]], capture_output=True, timeout=70)
    if p.returncode: raise RuntimeError("OWNED_START_FAILED")


def action(kind, **extra):
    status, data, error = c.action(admin, args.tenant, kind, **extra)
    if status != 202: raise RuntimeError("ACTION_REJECTED:" + kind + ":" + str(error))
    return data["operation_id"]


def complete(operation):
    outcome = c.wait(admin, operation, timeout=240)
    if outcome["status"] != "Succeeded": raise RuntimeError("OPERATION_FAILED:" + str(outcome["error_code"]))
    return outcome


def request(base, path="/api/method/ping"):
    return guest.get(base + path, timeout=20, allow_redirects=False)


def wait_error(operation, code):
    deadline = time.monotonic() + 120
    while time.monotonic() < deadline:
        status, data, error = c.rpc(admin, "get_operation", {"operation_id": operation})
        if status != 200: raise RuntimeError("POLL_FAILED")
        if data["error_code"] == code:
            native("stop-service", {"name": "provisioning-worker"})
            return data
        time.sleep(.15)
    raise RuntimeError("EXPECTED_FAULT_NOT_OBSERVED:" + code)


def admission():
    global admin
    # A job already admitted may finish; jobs admitted after pause must fail.
    key = "p2-probe-" + secrets.token_hex(8)
    job = native("queue", {"tenant_id": args.tenant, "key": key, "hold": 8})
    deadline = time.monotonic() + 30
    while time.monotonic() < deadline:
        state = native("queue-state", {"tenant_id": args.tenant, "key": key, **job})
        if state["stage"] == "started": break
        time.sleep(.2)
    check("P2-native-job-admitted-before-suspend", state["stage"] == "started", state)
    complete(action("suspend"))
    time.sleep(5)
    state = native("queue-state", {"tenant_id": args.tenant, "key": key, **job})
    check("P2-running-job-finishes-after-pause", state["status"] == "finished" and state["stage"] == "finished", state)
    key = "p2-probe-" + secrets.token_hex(8)
    job = native("queue", {"tenant_id": args.tenant, "key": key})
    time.sleep(2)
    state = native("queue-state", {"tenant_id": args.tenant, "key": key, **job})
    check("P2-queued-job-denied-on-paused-site", state["status"] == "failed" and state["stage"] is None, state)
    other_key = "p2-probe-" + secrets.token_hex(8)
    other_job = native("queue", {"tenant_id": args.continuity, "key": other_key})
    time.sleep(2)
    state = native("queue-state", {"tenant_id": args.continuity, "key": other_key, **other_job})
    check("P2-other-site-job-after-denial", state["status"] == "finished" and state["stage"] == "finished", state)
    check("P2-paused-file-denied", request(base, probe).status_code == 403, {})
    complete(action("resume"))
    # Lose Control Redis and all Control execution services with a durable job.
    native("stop-service", {"name": "provisioning-worker"})
    operation = action("suspend")
    native("redis-loss")
    for name in ("executor", "control-web", "control-cache", "control-queue"):
        native("stop-service", {"name": name})
    check("P2-control-plane-outage-data-plane-continuity", request(base).status_code == request(other_base).status_code == 200, {})
    check("P2-control-outage-static-file-continuity", request(base, probe).status_code == 200, {})
    start(); admin = c.session("admin")
    outcome = complete(operation)
    check("P2-durable-job-survives-control-redis-loss", outcome["operation_id"] == operation, outcome)
    check("P2-recovered-suspend-policy", request(base).status_code == 403 and request(other_base).status_code == 200, {})
    complete(action("resume"))
    # Data admission enforces UTC expiry even when both reconciler and CP web stop.
    until = (datetime.now(timezone.utc) + timedelta(seconds=25)).isoformat()
    complete(action("renew", valid_until=until))
    check("P2-license-before-expiry", request(base, probe).status_code == 200, {"until": until})
    native("stop-service", {"name": "provisioning-worker"})
    native("stop-service", {"name": "control-web"})
    delay = max(0, (datetime.fromisoformat(until) - datetime.now(timezone.utc)).total_seconds())
    time.sleep(delay + 1)
    check("P2-expired-http-with-control-down", request(base).status_code == 403, {})
    check("P2-expired-static-file-with-control-down", request(base, probe).status_code == 403, {})
    check("P2-expiry-other-site-continuity", request(other_base).status_code == 200, {})
    start(); admin = c.session("admin")
    deadline = time.monotonic() + 60
    while time.monotonic() < deadline:
        tenant = c.tenant(admin, args.tenant)
        if tenant["lifecycle"] == "Suspended": break
        time.sleep(1)
    check("P2-expiry-reconciled-after-recovery", tenant["lifecycle"] == "Suspended" and tenant["license_state"] == "Expired", tenant)
    # Explicit operational retirement preserves resources; no DROP operation exists.
    complete(action("decommission"))
    tenant = c.tenant(admin, args.tenant)
    state = native("site-state", {"tenant_id": args.tenant})
    check("P2-decommission-retains-database", tenant["lifecycle"] == "Archived" and state["db_exists"], state)
    check("P2-decommission-unpublishes-route", request(base).status_code == 421 and request(other_base).status_code == 200, {})


try:
    admin, guest = c.session("admin"), c.session()
    tenant, other = c.tenant(admin, args.tenant), c.tenant(admin, args.continuity)
    if args.mode == "registry-review":
        status, operation, error = c.rpc(admin, "get_operation", {"operation_id": tenant["operation_id"]})
        check("P2-forged-registry-keeps-manual-review", status == 200 and operation["status"] == "ManualReview" and operation["error_code"] == "MANIFEST_MISMATCH", operation)
        manifest = native("registry", {"kind": "status"})
        check("P2-reviewed-registry-pointer-valid", manifest.get("error") is None and manifest["generation"] > 0, manifest)
        status, _, error = c.action(admin, args.tenant, "retry")
        check("P2-forged-registry-cannot-blind-retry", status == 409 and error["code"] == "MANUAL_REVIEW_REQUIRED", {"http": status, "error": error})
        base = "https://" + tenant["slug"] + "." + c.marker["domain_suffix"] + ":" + str(c.marker["data_port"])
        check("P2-forged-registry-quarantines-target-only", request(base).status_code == 403 and request(other["site_url"]).status_code == 200, {})
        raise BatchComplete()
    check("P2-operations-owned-active-fixtures", tenant["lifecycle"] == other["lifecycle"] == "Active", [tenant["slug"], other["slug"]])
    base, other_base = tenant["site_url"], other["site_url"]
    probe = native("file-probe", {"tenant_id": args.tenant})["path"]
    r = request(base, probe)
    check("P2-active-static-file-admission", r.status_code == 200 and r.text == "Synthetic P2 admission probe\n", {"http": r.status_code})
    if args.mode == "admission":
        admission()
        raise BatchComplete()
    # Stage invalid configuration before the pointer changes.
    before = native("registry", {"kind": "status"})
    native("fault", {"ingress_invalid_once": True})
    operation = action("suspend")
    failed = wait_error(operation, "INGRESS_VALIDATION_FAILED")
    check("P2-ingress-validation-keeps-generation", native("registry", {"kind": "status"}) == before, failed)
    check("P2-failed-suspend-fails-closed-only-target", request(base).status_code == 403 and request(other_base).status_code == 200, {})
    start(); complete(operation)
    # Roll back a successfully validated candidate when health fails.
    before = native("registry", {"kind": "status"})
    native("fault", {"ingress_health_once": True})
    operation = action("resume")
    failed = wait_error(operation, "INGRESS_HEALTH_FAILED")
    check("P2-ingress-health-restores-last-good", native("registry", {"kind": "status"}) == before, failed)
    check("P2-rollback-other-tenant-continuity", request(other_base).status_code == 200 and request(base).status_code == 403, {})
    start(); complete(operation)
    # Stale signed publication and forged publication must not be compiled.
    for kind, code in (("stale", "STALE_REGISTRY"), ("forged", "MANIFEST_MISMATCH")):
        native("registry", {"kind": "save"}); registry_dirty = True
        native("registry", {"kind": kind})
        operation = action("suspend")
        failed = wait_error(operation, code)
        check("P2-registry-reject-" + kind, failed["error_code"] == code and request(other_base).status_code == 200, failed)
        native("registry", {"kind": "restore"}); registry_dirty = False
        if failed["status"] == "ManualReview":
            status, _, error = c.action(admin, args.tenant, "retry")
            check("P2-forged-registry-cannot-blind-retry", status == 409 and error["code"] == "MANUAL_REVIEW_REQUIRED", {"http": status, "error": error})
            start()
            check("P2-forged-registry-quarantines-target-only", request(base).status_code == 403 and request(other_base).status_code == 200, {})
            raise BatchComplete()
        start(); complete(operation); complete(action("resume"))
    check("P2-registry-restored-target-healthy", request(base).status_code == 200, {})
except BatchComplete:
    pass
except Exception as error:
    results.append({"test_id": "runner", "status": "FAIL", "actual": type(error).__name__ + ": " + str(error)[:240]})
finally:
    try:
        if registry_dirty: native("registry", {"kind": "restore"})
        native("fault", {}); start()
    except Exception as error:
        results.append({"test_id": "restore-runtime", "status": "FAIL", "actual": str(error)[:200]})
    c.close()
    failed = any(r["status"] == "FAIL" for r in results)
    report = {"run_id": args.evidence.name, "task_ids": ["P2-T2", "P2-T3", "P2-T4"],
        "finished_at": datetime.now(timezone.utc).isoformat(), "layer": "native-https/outage/ingress/RQ",
        "environment": {"control_site": c.marker["control_site"], "target": args.tenant, "continuity": args.continuity, "mode": args.mode},
        "commands": [{"command": "platform_operations.py", "exit_code": int(failed)}], "results": results,
        "limitations": ["Synthetic single-machine pool; no production HA or RTO claim. Control Redis loss is real FLUSHDB on the owned CP instances only."],
        "overall_status": "FAIL" if failed else "PASS"}
    (args.evidence / "result.json").write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    (args.evidence / "timeline.json").write_text(json.dumps(c.timeline, indent=2) + "\n", encoding="utf-8")
raise SystemExit(int(failed))
