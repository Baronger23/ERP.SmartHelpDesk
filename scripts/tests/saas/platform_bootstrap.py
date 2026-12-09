"""Fresh provisioning after native setup completion correction; no demo seed."""
import argparse
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from platform_client import PlatformClient

p = argparse.ArgumentParser(); p.add_argument("--runtime", type=Path, required=True)
p.add_argument("--tenant", required=True); p.add_argument("--evidence", type=Path, required=True)
args = p.parse_args(); args.evidence.mkdir(parents=True, exist_ok=False)
c = PlatformClient(args.runtime); rows = []
def check(name, condition, actual):
    rows.append({"test_id": name, "status": "PASS" if condition else "FAIL", "actual": actual})
    print(name, rows[-1]["status"], flush=True)
    if not condition: raise AssertionError(name)
try:
    admin = c.session("admin"); t = c.tenant(admin, args.tenant)
    check("P2-bootstrap-owned-requested", t["lifecycle"] == "Requested", t)
    status, data, error = c.action(admin, args.tenant, "confirm")
    check("P2-bootstrap-confirm-real", status == 202, {"http": status, "error": error})
    outcome = c.wait(admin, data["operation_id"], timeout=1200)
    check("P2-bootstrap-fresh-native-verify", outcome["status"] == "Succeeded", outcome)
    t = c.tenant(admin, args.tenant)
    check("P2-bootstrap-ready-remains-unpublished", t["lifecycle"] == "Ready" and t["license_state"] == "Pending" and t["site_url"] is None, t)
    run = subprocess.run(["wsl", "-d", "Ubuntu", "-u", "root", "--", c.marker["source_bench"] + "/env/bin/python",
        c.marker["repo"] + "/scripts/tests/saas/platform_test_control.py", "site-state", "--runtime", c.marker["root"]],
        input=json.dumps({"tenant_id": args.tenant}).encode(), capture_output=True, timeout=40)
    if run.returncode: raise RuntimeError("NATIVE_STATE_FAILED")
    state = json.loads(run.stdout)
    check("P2-bootstrap-native-home-complete", state["home"] == "workspace" and state["setup_complete"], state)
    check("P2-bootstrap-no-customers-seeded", state["customer_count"] == 0 and state["company_exists"] and state["owner_enabled"] and state["bootstrap"] and state["ai_disabled"], state)
except Exception as error:
    rows.append({"test_id": "runner", "status": "FAIL", "actual": type(error).__name__ + ": " + str(error)[:200]})
finally:
    c.close(); failed = any(x["status"] == "FAIL" for x in rows)
    report = {"run_id": args.evidence.name, "finished_at": datetime.now(timezone.utc).isoformat(), "task_ids": ["P2-T2"],
        "layer": "native-fresh-provisioning", "environment": {"control_site": c.marker["control_site"]},
        "commands": [{"command": "platform_bootstrap.py", "exit_code": int(failed)}], "results": rows,
        "limitations": ["Existing owned Requested row is confirmed into a new native site; intentionally remains Pending activation."],
        "overall_status": "FAIL" if failed else "PASS"}
    (args.evidence / "result.json").write_text(json.dumps(report, indent=2) + "\n")
    (args.evidence / "timeline.json").write_text(json.dumps(c.timeline, indent=2) + "\n")
raise SystemExit(int(failed))
