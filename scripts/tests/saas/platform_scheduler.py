"""Native scheduler lock and per-site admission through a real lifecycle cycle."""
import argparse
import json
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path
from platform_client import PlatformClient

p = argparse.ArgumentParser(); p.add_argument("--runtime", type=Path, required=True)
p.add_argument("--tenant", required=True); p.add_argument("--other", required=True)
p.add_argument("--evidence", type=Path, required=True)
args = p.parse_args(); args.evidence.mkdir(parents=True, exist_ok=False)
c = PlatformClient(args.runtime); rows, snapshots = [], []
def check(name, condition, actual):
    rows.append({"test_id": name, "status": "PASS" if condition else "FAIL", "actual": actual})
    print(name, rows[-1]["status"], flush=True)
    if not condition: raise AssertionError(name)
def state():
    p = subprocess.run(["wsl", "-d", "Ubuntu", "-u", "root", "--", c.marker["source_bench"] + "/env/bin/python",
        c.marker["repo"] + "/scripts/tests/saas/platform_test_control.py", "scheduler-state", "--runtime", c.marker["root"]],
        input=b"{}", capture_output=True, timeout=30)
    if p.returncode: raise RuntimeError("NATIVE_SCHEDULER_PROBE_FAILED")
    data = json.loads(p.stdout); snapshots.append(data); return data
def transition(kind):
    status, d, error = c.action(admin, args.tenant, kind)
    if status != 202: raise RuntimeError("ACTION_REJECTED")
    if c.wait(admin, d["operation_id"], timeout=120)["status"] != "Succeeded": raise RuntimeError("OPERATION_FAILED")
def observed(enabled):
    deadline = time.monotonic() + 45
    while time.monotonic() < deadline:
        data = state(); entries = {x["site"]: x["admitted"] for x in data["sites"]}
        if entries.get(host) == enabled and entries.get(other_host) is True: return data
        time.sleep(1)
    raise RuntimeError("SCHEDULER_STATE_TIMEOUT")
try:
    admin = c.session("admin"); a, b = c.tenant(admin, args.tenant), c.tenant(admin, args.other)
    host, other_host = [x["slug"] + "." + c.marker["domain_suffix"] for x in (a, b)]
    check("P2-scheduler-active-fixtures", a["lifecycle"] == b["lifecycle"] == "Active", [host, other_host])
    d = observed(True)
    age = (datetime.now(timezone.utc) - datetime.fromisoformat(d["at"])).total_seconds()
    check("P2-scheduler-native-lock-running", d["native_running"] and 0 <= age < 25, {"native_running": d["native_running"], "age_seconds": age})
    transition("suspend"); d = observed(False)
    check("P2-scheduler-denies-suspended-only", d["native_running"], d)
    transition("resume"); d = observed(True)
    check("P2-scheduler-restored-after-resume", d["native_running"], d)
    status, tenants, error = c.rpc(admin, "list_tenants", {"limit": 100})
    pending = [x["slug"] + "." + c.marker["domain_suffix"] for x in tenants["items"] if x["license_state"] == "Pending"]
    admitted = {x["site"] for x in d["sites"] if x["admitted"]}
    check("P2-scheduler-pending-sites-not-admitted", bool(pending) and not admitted.intersection(pending), {"pending_count": len(pending), "admitted_count": len(admitted)})
except Exception as error:
    rows.append({"test_id": "runner", "status": "FAIL", "actual": type(error).__name__ + ": " + str(error)[:180]})
finally:
    try:
        if c.tenant(admin, args.tenant)["lifecycle"] == "Suspended": transition("resume")
    except Exception: rows.append({"test_id": "restore", "status": "FAIL", "actual": "Manual restore needed"})
    c.close(); failed = any(x["status"] == "FAIL" for x in rows)
    report = {"run_id": args.evidence.name, "task_ids": ["P2-T4"], "finished_at": datetime.now(timezone.utc).isoformat(),
        "layer": "native-scheduler/https", "environment": {"control_site": c.marker["control_site"]},
        "commands": [{"command": "platform_scheduler.py", "exit_code": int(failed)}], "results": rows,
        "limitations": ["Native health lock proves live scheduler process, not HA or a production queue-lag SLO."], "overall_status": "FAIL" if failed else "PASS"}
    (args.evidence / "result.json").write_text(json.dumps(report, indent=2) + "\n")
    (args.evidence / "scheduler-snapshots.json").write_text(json.dumps(snapshots, indent=2) + "\n")
raise SystemExit(int(failed))
