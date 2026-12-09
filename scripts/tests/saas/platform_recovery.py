"""Resume the same failed operation and verify real Tenant Admin Desk access."""
import argparse
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from platform_client import PlatformClient

parser = argparse.ArgumentParser()
parser.add_argument("--runtime", type=Path, required=True)
parser.add_argument("--fixture", type=Path, required=True)
parser.add_argument("--evidence", type=Path, required=True)
args = parser.parse_args()
args.evidence.mkdir(parents=True, exist_ok=False)
client = PlatformClient(args.runtime)
fixture = json.loads(args.fixture.read_text(encoding="utf-8"))
results = []

def check(name, condition, actual):
    results.append({"test_id": name, "status": "PASS" if condition else "FAIL", "actual": actual})
    print(name, results[-1]["status"], flush=True)
    if not condition: raise AssertionError(name)

try:
    admin = client.session("admin")
    tenant = client.tenant(admin, fixture["tenant_id"])
    original_operation = tenant["operation_id"]
    if tenant["lifecycle"] == "Failed":
        status, data, error = client.action(admin, tenant["tenant_id"], "retry")
        check("P2-recovery-same-operation", status == 202 and data["operation_id"] == original_operation, {"http": status, "operation_id": data.get("operation_id") if data else None, "error": error})
    operation = client.wait(admin, original_operation)
    check("P2-recovery-provision", operation["status"] == "Succeeded", operation)
    tenant = client.tenant(admin, fixture["tenant_id"])
    check("P2-ready-pending", tenant["lifecycle"] == "Ready" and tenant["license_state"] == "Pending" and not tenant["site_url"], tenant)
    base = f"https://{tenant['slug']}.{client.marker['domain_suffix']}:{client.marker['data_port']}"
    check("P2-unpublished-site", admin.get(base + "/login", timeout=20).status_code in {403, 421}, "Ingress denies unactivated host")
    status, data, error = client.action(admin, tenant["tenant_id"], "activate")
    check("P2-activate-accepted", status == 202, {"http": status, "error": error})
    operation = client.wait(admin, data["operation_id"])
    check("P2-activation-complete", operation["status"] == "Succeeded", operation)
    tenant = client.tenant(admin, fixture["tenant_id"])
    script = "/mnt/d/VS_Code/problems.Python/CSHTTT/ERP.SmartHelpDesk/infra/deploy/platform_local.py"
    subprocess.run(["wsl", "-d", "Ubuntu", "-u", "root", "--", "/usr/bin/python3", script, "credentials",
        "--run-id", client.marker["run_id"], "--runtime", client.marker["root"]], check=True, capture_output=True)
    credential = next(row for row in json.loads((args.runtime / "operator/tenant-credentials.json").read_text(encoding="utf-8")) if row["tenant_id"] == tenant["tenant_id"])
    tenant_session = client.session(credential["email"], base=base, password=credential["password"])
    desk = tenant_session.get(base + "/desk", timeout=30)
    check("P2-native-tenant-admin-desk", desk.status_code == 200 and "Tenant Administrator" in desk.text, {"http": desk.status_code, "title_present": "Tenant Administrator" in desk.text})
    results.append({"test_id": "P2-active-url", "status": "PASS" if tenant["site_url"] == base else "FAIL", "actual": tenant})
except Exception as error:
    results.append({"test_id": "runner", "status": "FAIL", "actual": type(error).__name__ + ": " + str(error)[:300]})
finally:
    client.close()
    (args.evidence / "timeline.json").write_text(json.dumps(client.timeline, indent=2) + "\n", encoding="utf-8")
    report = {"run_id": args.evidence.name, "finished_at": datetime.now(timezone.utc).isoformat(), "task_ids": ["P2"],
        "layer": "http/native/recovery", "environment": {"control_site": client.marker["control_site"]},
        "commands": [{"command": "platform_recovery.py", "exit_code": int(any(r["status"] == "FAIL" for r in results))}],
        "results": results, "limitations": ["API recovery; browser and OS privilege acceptance are separate."],
        "overall_status": "FAIL" if any(r["status"] == "FAIL" for r in results) else "PASS"}
    (args.evidence / "result.json").write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
raise SystemExit(report["commands"][0]["exit_code"])
