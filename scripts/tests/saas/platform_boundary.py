"""Actual P2 ingress, native file, Company and cross-origin session checks."""
import argparse
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from platform_client import PlatformClient

p = argparse.ArgumentParser()
p.add_argument("--runtime", type=Path, required=True)
p.add_argument("--tenant", required=True)
p.add_argument("--other", required=True)
p.add_argument("--evidence", type=Path, required=True)
args = p.parse_args(); args.evidence.mkdir(parents=True, exist_ok=False)
c = PlatformClient(args.runtime); results = []

def check(name, passed, actual):
    results.append({"test_id": name, "status": "PASS" if passed else "FAIL", "actual": actual})
    print(name, results[-1]["status"], flush=True)
    if not passed: raise AssertionError(name)

try:
    admin = c.session("admin"); owner = c.session("owner"); guest = c.session()
    a, b = c.tenant(admin, args.tenant), c.tenant(admin, args.other)
    credentials = json.loads((args.runtime / "operator/tenant-credentials.json").read_text())
    ca, cb = [next(x for x in credentials if x["tenant_id"] == name) for name in (args.tenant, args.other)]
    sa = c.session(ca["email"], base=a["site_url"], password=ca["password"])
    sb = c.session(cb["email"], base=b["site_url"], password=cb["password"])
    r = sa.get(a["site_url"] + "/api/resource/Company", timeout=20)
    check("P2-native-company-positive", r.status_code == 200 and [x["name"] for x in r.json()["data"]] == [a["display_name"]], {"http": r.status_code, "company_count": len(r.json().get("data", []))})
    headers = {"X-Frappe-Site-Name": cb["site_key"], "X-SHD-Ingress-Token": "forged", "X-Forwarded-Host": cb["site_key"], "Forwarded": "host=attacker.invalid"}
    r = sa.get(a["site_url"] + "/api/resource/Company", headers=headers, timeout=20)
    check("P2-forged-routing-headers-stay-canonical", r.status_code == 200 and [x["name"] for x in r.json()["data"]] == [a["display_name"]], {"http": r.status_code})
    for name, source in (("control", owner), ("other-tenant", sb)):
        forced = c.session()
        forced.cookies.clear()
        forced.cookies.set("sid", source.cookies.get("sid"))
        forced.cookies.set("user_id", "Administrator")
        r = forced.get(a["site_url"] + "/api/method/frappe.auth.get_logged_user", timeout=20)
        check("P2-cross-" + name + "-session-denied", r.status_code in {401, 403}, {"http": r.status_code})
    unknown = "https://unknown-owned." + c.marker["domain_suffix"] + ":" + str(c.marker["data_port"])
    r = guest.get(unknown + "/api/method/ping", timeout=20)
    check("P2-unknown-host-denied", r.status_code == 421, {"http": r.status_code})
    r = sa.get(a["site_url"] + "/api/method/ping", headers={"Host": cb["site_key"] + ":" + str(c.marker["data_port"])}, timeout=20)
    check("P2-sni-host-mismatch-denied", r.status_code == 421, {"http": r.status_code})
    native = subprocess.run(["wsl", "-d", "Ubuntu", "-u", "root", "--", c.marker["source_bench"] + "/env/bin/python",
        c.marker["repo"] + "/scripts/tests/saas/platform_test_control.py", "private-file", "--runtime", c.marker["root"]],
        input=json.dumps({"tenant_id": args.tenant}).encode(), capture_output=True, timeout=40)
    if native.returncode: raise RuntimeError("PRIVATE_FIXTURE_FAILED")
    url = json.loads(native.stdout)["url"]
    r = sa.get(a["site_url"] + url, timeout=20)
    check("P2-native-private-file-positive", r.status_code == 200 and r.content == b"Synthetic private P2 evidence\n", {"http": r.status_code})
    r = guest.get(a["site_url"] + url, timeout=20)
    check("P2-native-private-file-guest-denied", r.status_code in {401, 403}, {"http": r.status_code})
    r = sb.get(b["site_url"] + url, timeout=20)
    check("P2-private-file-other-site-no-data", r.status_code in {403, 404}, {"http": r.status_code})
    r = sa.get(a["site_url"] + "/protected/" + url.lstrip("/"), timeout=20)
    check("P2-protected-location-internal-only", r.status_code == 404, {"http": r.status_code})
    native = subprocess.run(["wsl", "-d", "Ubuntu", "-u", "root", "--", "curl", "--silent", "--max-time", "15",
        "--unix-socket", c.marker["root"] + "/data/run/web.sock", "--output", "/dev/null", "--write-out", "%{http_code}",
        "--header", "X-Frappe-Site-Name: " + ca["site_key"], "http://localhost/api/method/ping"], capture_output=True, timeout=25)
    check("P2-direct-backend-without-trust-denied", native.returncode == 0 and native.stdout.strip() == b"403", {"http": native.stdout.decode()[:3]})
except Exception as error:
    results.append({"test_id": "runner", "status": "FAIL", "actual": type(error).__name__ + ": " + str(error)[:180]})
finally:
    c.close(); failed = any(x["status"] == "FAIL" for x in results)
    report = {"run_id": args.evidence.name, "task_ids": ["P2-T3", "P2-T4"], "finished_at": datetime.now(timezone.utc).isoformat(),
        "layer": "https/native-file/ingress", "environment": {"control_site": c.marker["control_site"]},
        "commands": [{"command": "platform_boundary.py", "exit_code": int(failed)}], "results": results,
        "limitations": ["Synthetic Company attachment uses native File permission; no service workflow fixtures are created."],
        "overall_status": "FAIL" if failed else "PASS"}
    (args.evidence / "result.json").write_text(json.dumps(report, indent=2) + "\n")
raise SystemExit(int(failed))
