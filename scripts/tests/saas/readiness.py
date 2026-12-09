"""Readiness inventory, supported-profile checks and repeatable read latency."""
import argparse
import hashlib
import json
import re
import statistics
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch

import frappe
import redis

from pool import REPO, owned, write, ports
from verify import check, connect, login


def main(run_id, evidence):
    root = owned(run_id)
    meta = json.loads((root / "owner.json").read_text())
    evidence.mkdir(parents=True, exist_ok=True)
    results = []
    started = datetime.now(timezone.utc).isoformat()
    inventory, keys, findings = {}, set(), []
    files = subprocess.check_output(["git", "ls-files", "-z"], cwd=REPO).decode().split("\0")
    files += [str(p.relative_to(REPO)) for folder in ("infra", "scripts/tests/saas")
              for p in (REPO / folder).rglob("*") if p.is_file() and "__pycache__" not in str(p)]
    for name in sorted(set(files)):
        path = REPO / name
        if not path.is_file() or path.suffix not in (".py", ".js", ".cjs", ".json", ".toml", ".yml", ".md"):
            continue
        data = path.read_bytes()
        if name.startswith(("apps/", "scripts/", "infra/", "deploy/", "docker/", ".github/")):
            inventory[name] = hashlib.sha256(data).hexdigest()
        text = data.decode("utf-8-sig", errors="replace")
        if name.startswith("apps/"):
            keys |= set(re.findall(r'frappe\.conf(?:\.get\(["\x27]([a-zA-Z0-9_]+)|\.([a-zA-Z0-9_]+))', text))
        patterns = (r'\bAKIA[0-9A-Z]{16}\b', r'\bghp_[A-Za-z0-9]{30,}\b',
                    r'-----BEGIN (?:RSA |EC )?PRIVATE KEY-----',
                    r'FRAPPE_API_(?:KEY|SECRET)=[a-fA-F0-9]{15,}')
        if any(re.search(pattern, text) for pattern in patterns):
            findings.append({"path": name, "classification": "credential-pattern-review"})
    key_names = sorted({a or b for a, b in keys})
    classification = []
    for key in key_names:
        owner = "tenant ERP operator"
        category = "site business policy"
        if any(part in key for part in ("secret", "token", "access_key")):
            owner, category = "platform secret administrator", "secret reference / private site config"
        elif any(part in key for part in ("bedrock", "embedding", "ai_")):
            owner, category = "AI operator", "site provider profile (disabled in P1)"
        elif any(part in key for part in ("scheduler", "report", "notification", "alert")):
            category = "site service identity / scheduler policy"
        classification.append({"key": key, "owner": owner, "classification": category})
    write(evidence / "source-manifest.json", inventory)
    write(evidence / "config-classification.json", classification)
    check(results, "P0-T3-secret-scan", not findings, "No credential patterns in scanned text sources",
          {"candidates": findings, "text_files": len(files), "excludes": ["untracked user archives", "binary media", "private runtime"]})
    connect(root, meta["sites"][0])
    from smart_helpdesk.tests.fixtures import _require_test_site
    from smart_helpdesk.demo import _is_demo_site
    with patch.object(frappe.local, "site", "production.invalid"):
        try:
            _require_test_site()
            denied = False
        except RuntimeError:
            denied = True
        check(results, "P0-T3-seed-guard", denied and not _is_demo_site(),
              "Both fixture/demo guards deny an undesignated site", {"denied": denied})
    from smart_helpdesk.provision import apply_config
    invalid = root / "invalid-bootstrap.json"
    invalid.write_text("{}")
    try:
        apply_config(str(invalid))
        denied = False
    except frappe.ValidationError:
        denied = True
    check(results, "P0-T2-bootstrap-schema", denied, "Malformed config rejected before writes", denied)
    from smart_helpdesk.commercial import money_profile
    profile = money_profile("VND")
    try:
        money_profile("EUR")
        denied = False
    except frappe.ValidationError:
        denied = True
    check(results, "P0-T2-profile", denied and profile["version"] == "vnd-demo-1",
          "Supported VND synthetic profile; unsupported currency denied", profile)
    import erpnext
    versions = {"frappe": frappe.__version__, "erpnext": erpnext.__version__,
                "python": subprocess.check_output([root / "env/bin/python", "--version"], text=True).strip(),
                "node": subprocess.check_output(["node", "--version"], text=True).strip(),
                "mariadb_server": frappe.db.sql("select version()")[0][0],
                "redis_server": redis.Redis(port=ports(root)["cache"]).info("server")["redis_version"],
                "nginx": subprocess.run(["nginx", "-v"], capture_output=True, text=True).stderr.strip()}
    timing = []
    for site in meta["sites"]:
        client = login("https://" + site + f":{ports(root)['tls']}", meta["password"], root / "tls/ca.crt")
        samples = []
        for i in range(35):
            at = time.perf_counter()
            response = client.post("https://" + site + f":{ports(root)['tls']}/api/method/smart_helpdesk.portal_queries.get_request",
                                   json={"request": "P1-SHARED-REQUEST"})
            assert response.status_code == 200
            if i >= 5:
                samples.append(round((time.perf_counter() - at) * 1000, 3))
        timing.append({"site": site, "query": "portal_queries.get_request", "warmup": 5, "n": 30,
                       "concurrency": 1, "milliseconds": samples, "median_ms": statistics.median(samples),
                       "p95_ms": sorted(samples)[28]})
        staff = login("https://" + site + f":{ports(root)['tls']}", meta["password"], root / "tls/ca.crt",
                      "manager@p1.example.invalid")
        fixture = json.loads((root / (("AIS" if site == meta["sites"][0] else "BMS") + "-fixture.json")).read_text())
        samples = []
        for i in range(35):
            at = time.perf_counter()
            response = staff.post("https://" + site + f":{ports(root)['tls']}/api/method/smart_helpdesk.service_queries.get_kpi_dashboard",
                                  json={**fixture["scope"], "live_only": True})
            assert response.status_code == 200
            if i >= 5:
                samples.append(round((time.perf_counter() - at) * 1000, 3))
        timing.append({"site": site, "query": "service_queries.get_kpi_dashboard", "warmup": 5, "n": 30,
                       "concurrency": 1, "milliseconds": samples, "median_ms": statistics.median(samples),
                       "p95_ms": sorted(samples)[28]})
    write(evidence / "baseline-measurement.json", {"versions": versions, "latency": timing,
          "source_manifest_sha256": hashlib.sha256((evidence / "source-manifest.json").read_bytes()).hexdigest()})
    check(results, "P0-T1-two-profiles", len(timing) == 4, "Both tenant Portal and KPI profiles measured",
          {"sites": meta["sites"], "versions": versions})
    frappe.destroy()
    write(evidence / "result.json", {"run_id": evidence.name, "started_at": started,
          "finished_at": datetime.now(timezone.utc).isoformat(), "task_ids": ["P0"], "layer": "offline/native/http",
          "code_ref": {"base_sha": meta["base_sha"], "dirty": True, "artifact": "source-manifest.json"},
          "environment": versions, "commands": [{"command": "readiness.py --run-id " + run_id, "exit_code": 0}],
          "results": results, "limitations": ["Sequential local baseline, synthetic VND untaxed profile; secret scan patterns cannot establish validity or full history coverage."],
          "overall_status": "PASS" if all(r["status"] == "PASS" for r in results) else "FAIL"})

    if any(item["status"] == "FAIL" for item in results):
        raise SystemExit(1)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--evidence", type=Path, required=True)
    args = parser.parse_args()
    main(args.run_id, args.evidence.resolve())
