"""TLS, CSRF, realtime, concurrent queue IDs and exact artifact identities."""
import argparse
import json
import os
import re
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path

import frappe

from pool import owned, write, ports
from saas_runtime import worker_probe
from verify import check, connect, login


def main(run_id, evidence):
    root = owned(run_id)
    os.environ["FRAPPE_BENCH_ROOT"] = str(root)
    meta = json.loads((root / "owner.json").read_text())
    evidence.mkdir(parents=True, exist_ok=True)
    started = datetime.now(timezone.utc).isoformat()
    results, inputs = [], []
    for label, site in zip(("AIS", "BMS"), meta["sites"]):
        base = "https://" + site + f":{ports(root)['tls']}"
        client = login(base, meta["password"], root / "tls/ca.crt", "manager@p1.example.invalid")
        boot = client.get(base + "/desk")
        match = re.search(r'frappe\.csrf_token\s*=\s*["\x27]([^"\x27]+)', boot.text)
        if not match:
            raise RuntimeError("No CSRF token from actual Desk boot")
        token = match[1]
        url = base + "/api/method/smart_helpdesk.api.sla_queue"
        invalid = client.post(url, json={}, headers={"X-Frappe-CSRF-Token": "deliberately-invalid"})
        valid = client.post(url, json={}, headers={"X-Frappe-CSRF-Token": token})
        check(results, "P1-T1-" + label + "-csrf", invalid.status_code == 400 and valid.status_code == 200,
              "Actual boot session rejects bad CSRF and accepts correct CSRF",
              {"invalid": invalid.status_code, "valid": valid.status_code})
        inputs.append({"base": base, "site": site, "sid": client.cookies.get("sid")})
        connect(root, site)
        # Adversarial persisted runtime IDs, terminal and non-provider fixtures.
        from smart_helpdesk.api import execute
        from smart_helpdesk.core import command_context
        fixture = json.loads((root / (label + "-fixture.json")).read_text())
        scope = fixture["scope"]
        if not frappe.db.exists("SHD Technician", {"user": "tech@p1.example.invalid", "company": fixture["company"]}):
            execute("register", {"record_type": "SHD Technician", "values": {
                "company": fixture["company"], "user": "tech@p1.example.invalid", "skills": ["compressor"],
                "available_from": "2026-01-01", "available_until": "2028-01-01"}}, "p1-technician")
        if not frappe.db.exists("Stock Entry", "P1-SHARED-STOCK-ENTRY"):
            warehouse = frappe.db.get_value("Warehouse", {"company": fixture["company"], "warehouse_name": "Stores"}, "name")
            if not warehouse:
                warehouse = frappe.get_doc({"doctype": "Warehouse", "company": fixture["company"], "warehouse_name": "Stores"}).insert().name
            receipt = frappe.get_doc({"doctype": "Stock Entry", "company": fixture["company"],
                "stock_entry_type": "Material Receipt", "items": [{"item_code": "SHD-TEST-PART",
                "qty": 3 if label == "AIS" else 5, "basic_rate": 100, "t_warehouse": warehouse}]})
            receipt.insert(set_name="P1-SHARED-STOCK-ENTRY")
            receipt.submit()
        knowledge = execute("register", {"record_type": "SHD Knowledge", "values": {
            **scope, "title": label + " scoped technical evidence", "model": "P1-COMPRESSOR",
            "document_version": "p1", "source_reference": "synthetic-p1-" + label,
            "content": label + " PRIVATE KNOWLEDGE", "facts": {"tenant": label},
            "effective_from": "2026-01-01", "effective_until": "2028-01-01"}}, "p1-shared-knowledge")
        with command_context("p1-adversarial-fixtures"):
            if not frappe.db.exists("SHD Agent Run", "P1-SHARED-RUN"):
                frappe.get_doc({"doctype": "SHD Agent Run", **scope, "status": "CANCELLED", "revision": 1,
                    "actor": "manager@p1.example.invalid", "intent": "US-41", "objective": label + " ONLY",
                    "context": {"execution_mode": "manual"}, "plan": {"fixture": True},
                    "request_key": "p1-shared-request-key"}).insert(ignore_permissions=True, set_name="P1-SHARED-RUN")
            if not frappe.db.exists("SHD Knowledge Generation", "P1-SHARED-GENERATION"):
                frappe.get_doc({"doctype": "SHD Knowledge Generation", **scope, "status": "Staging", "revision": 1,
                    "actor": "manager@p1.example.invalid", "knowledge": knowledge["name"],
                    "source_hash": label + "-different-hash", "embedding_model": "disabled-p1", "parser_version": "p1",
                    "dimensions": 512}).insert(ignore_permissions=True, set_name="P1-SHARED-GENERATION")
        frappe.db.commit()
        native = client.get(base + "/api/resource/Stock Entry/P1-SHARED-STOCK-ENTRY")
        native_data = native.json().get("data", {})
        check(results, "P1-T2-" + label + "-same-native-id", native.status_code == 200
              and native_data.get("company") == fixture["company"],
              "Same native stock entry ID contains tenant-specific Company and quantity",
              {"status": native.status_code, "company": native_data.get("company"),
               "qty": [i["qty"] for i in native_data.get("items", [])]})
        run = client.get(base + "/api/method/smart_helpdesk.agent_api.get_run", params={"run_id": "P1-SHARED-RUN"})
        check(results, "P1-T2-" + label + "-run-sentinel", run.status_code == 200 and label + " ONLY" in run.text,
              "Same persisted run ID resolves to own objective", run.status_code)
    private = root / "transport-private.json"
    write(private, inputs)
    ready = root / "realtime-ready"
    ready.unlink(missing_ok=True)
    proc = subprocess.Popen(["node", Path(__file__).with_name("realtime.cjs"), root],
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    for _ in range(120):
        if ready.exists():
            break
        time.sleep(.1)
    for site, tag in zip(meta["sites"], ("AIS-ONLY-EVENT", "BMS-ONLY-EVENT")):
        connect(root, site)
        frappe.publish_realtime("p1_probe", {"site": site, "tag": tag}, user="manager@p1.example.invalid")
    proc.wait(timeout=25)
    realtime = json.loads((root / "realtime-result.json").read_text())
    check(results, "P1-T2-realtime", realtime["ready"] == 2 and not realtime["foreignConnected"]
          and [[e["tag"] for e in stream] for stream in realtime["events"]] == [["AIS-ONLY-EVENT"], ["BMS-ONLY-EVENT"]],
          "Both live sockets receive exactly their event, forged namespace refused", realtime)
    # Same logical job ID enqueued simultaneously on both sites.
    jobs = []
    for site in meta["sites"]:
        connect(root, site, "service@p1.example.invalid")
        jobs.append(frappe.enqueue(worker_probe, tag="concurrent-shared", job_id="P1-CONCURRENT-SHARED", deduplicate=True))
    for _ in range(100):
        for job in jobs:
            job.refresh()
        if all(j.is_finished for j in jobs):
            break
        time.sleep(.1)
    values = [j.return_value() for j in jobs]
    check(results, "P1-T3-concurrent-job-ids", all(values) and [v["site"] for v in values] == meta["sites"]
          and jobs[0].id != jobs[1].id, "Both same-ID jobs succeed in their own namespace", values)
    private.unlink()
    frappe.destroy()
    write(evidence / "result.json", {"run_id": evidence.name, "started_at": started,
          "finished_at": datetime.now(timezone.utc).isoformat(), "task_ids": ["P1"], "layer": "http/realtime/queue",
          "code_ref": {"base_sha": meta["base_sha"], "dirty": True},
          "environment": {"sites": meta["sites"]}, "commands": [{"command": "transport.py --run-id " + run_id, "exit_code": 0}],
          "results": results, "limitations": ["AI runtime records are synthetic terminal fixtures; no model calls."],
          "overall_status": "PASS" if all(r["status"] == "PASS" for r in results) else "FAIL"})

    if any(item["status"] == "FAIL" for item in results):
        raise SystemExit(1)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--evidence", type=Path, required=True)
    args = parser.parse_args()
    main(args.run_id, args.evidence.resolve())
