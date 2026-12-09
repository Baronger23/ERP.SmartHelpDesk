"""Real Control Plane HTTP/session/CSRF and new tenant provisioning smoke.

Reads only an owned synthetic P2 runtime; credentials never enter evidence.
"""
import argparse
import hashlib
import json
import socket
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path

import requests


def main(runtime, evidence):
    marker = json.loads((runtime / "owner.json").read_text(encoding="utf-8"))
    if not marker.get("synthetic") or not marker["domain_suffix"].endswith(".localhost"):
        raise RuntimeError("Owned synthetic P2 runtime required")
    credentials = json.loads((runtime / "operator/demo-credentials.json").read_text(encoding="utf-8"))
    original = socket.getaddrinfo
    socket.getaddrinfo = lambda host, *args, **kwargs: original("127.0.0.1" if str(host).endswith(marker["domain_suffix"]) else host, *args, **kwargs)
    base = f"https://{marker['control_site']}:{marker['control_port']}"
    evidence.mkdir(parents=True, exist_ok=False)
    results, timeline = [], []
    started = datetime.now(timezone.utc).isoformat()
    def check(name, condition, expected, actual):
        results.append({"test_id": name, "status": "PASS" if condition else "FAIL", "expected": expected, "actual": actual})
        print(name, results[-1]["status"], flush=True)
        if not condition: raise AssertionError(name)
    def client(persona=None):
        session = requests.Session(); session.trust_env = False; session.verify = str(runtime / "tls/ca.crt")
        if persona:
            response = session.post(base + "/api/method/login", data={"usr": credentials[persona], "pwd": credentials["password"]}, timeout=20)
            if response.status_code != 200: raise RuntimeError("Synthetic login failed")
        data = session.get(base + "/api/method/shd_platform.api.v1.bootstrap", timeout=20).json()["message"]["data"]
        session.headers["X-Frappe-CSRF-Token"] = data["csrf_token"]
        return session
    def rpc(session, method, data=None, post=False):
        path = base + "/api/method/shd_platform.api.v1." + method
        response = session.post(path, json=data or {}, timeout=30) if post else session.get(path, params=data or {}, timeout=30)
        envelope = response.json()["message"]
        return response.status_code, envelope.get("data"), envelope.get("error")
    def await_job(admin, operation_id):
        last = None
        for _ in range(450):
            status, operation, error = rpc(admin, "get_operation", {"operation_id": operation_id})
            if status != 200: raise RuntimeError("Operation polling failed")
            state = [operation["status"], operation["step"], operation["attempts"], operation["error_code"]]
            if state != last:
                timeline.append({"at": datetime.now(timezone.utc).isoformat(), "operation_id": operation_id, "state": state})
                print("OPERATION", state, flush=True); last = state
            if operation["status"] in {"Succeeded", "Failed", "ManualReview"}: return operation
            time.sleep(2)
        raise RuntimeError("Provisioning timeout")
    try:
        guest, owner, other, admin = client(), client("owner"), client("other"), client("admin")
        status, _, _ = rpc(guest, "list_tenants")
        check("P2-auth-guest", status in {401,403}, "Guest cannot read tenant registry", status)
        payload = {"slug": "minh-an-" + uuid.uuid4().hex[:7], "display_name": "Minh An Maintenance Synthetic", "region": "local", "profile": "vn-vnd-1"}
        key = str(uuid.uuid4())
        status, first, _ = rpc(owner, "request_tenant", {"payload": payload, "idempotency_key": key}, True)
        check("P2-register", status == 201 and first["tenant"]["lifecycle"] == "Requested", "Real registration creates a pending tenant", {"http": status, "response": first})
        tenant_id = first["tenant_id"]
        (evidence / "fixture.json").write_text(json.dumps({"tenant_id": tenant_id, "slug": payload["slug"]}, indent=2) + "\n", encoding="utf-8")
        status, replay, _ = rpc(owner, "request_tenant", {"payload": payload, "idempotency_key": key}, True)
        check("P2-duplicate", status == 201 and replay["tenant_id"] == tenant_id, "Same key/body returns the same tenant", status)
        status, _, error = rpc(owner, "request_tenant", {"payload": {**payload,"display_name":"Different body"}, "idempotency_key": key}, True)
        check("P2-key-conflict", status == 409 and error["code"] == "IDEMPOTENCY_CONFLICT", "Changed body is rejected", {"http":status,"error":error})
        status, _, _ = rpc(other, "get_tenant", {"tenant_id": tenant_id})
        check("P2-owner-scope", status == 404, "Other owner cannot read this tenant", status)
        action = {"tenant_id": tenant_id, "kind": "confirm", "expected_version": first["tenant"]["version"], "reason": "Reviewed synthetic onboarding"}
        status, _, _ = rpc(owner, "request_operation", {"payload":action,"idempotency_key":str(uuid.uuid4())}, True)
        check("P2-owner-admin-deny", status == 403, "Owner cannot confirm provisioning", status)
        status, queued, _ = rpc(admin, "request_operation", {"payload":action,"idempotency_key":str(uuid.uuid4())}, True)
        check("P2-admin-confirm", status == 202, "Admin confirmation queues a durable job", queued)
        operation = await_job(admin, queued["operation_id"])
        check("P2-provision", operation["status"] == "Succeeded", "New site installs and passes postconditions", operation)
        _, tenant, _ = rpc(owner, "get_tenant", {"tenant_id":tenant_id})
        check("P2-before-activation", tenant["lifecycle"] == "Ready" and tenant["license_state"] == "Pending" and not tenant["site_url"], "Ready site is not yet accessible", tenant)
        status, queued, _ = rpc(admin, "request_operation", {"payload":{"tenant_id":tenant_id,"kind":"activate","expected_version":tenant["version"],"reason":"Manual activation approved for synthetic evaluation"},"idempotency_key":str(uuid.uuid4())},True)
        check("P2-manual-activation", status == 202, "Manual license approval queues activation", queued)
        operation = await_job(admin, queued["operation_id"])
        check("P2-active", operation["status"] == "Succeeded", "Ingress and dispatch activation acknowledged", operation)
        _, tenant, _ = rpc(owner,"get_tenant",{"tenant_id":tenant_id})
        check("P2-tenant-url", tenant["lifecycle"] == "Active" and bool(tenant["site_url"]), "Only active tenant has a site URL", tenant)
    except Exception as error:
        results.append({"test_id":"runner","status":"FAIL","expected":"All steps execute","actual":type(error).__name__})
    finally:
        socket.getaddrinfo = original
        (evidence / "timeline.json").write_text(json.dumps(timeline,indent=2)+"\n",encoding="utf-8")
        report={"run_id":evidence.name,"started_at":started,"finished_at":datetime.now(timezone.utc).isoformat(),
            "task_ids":["P2"],"layer":"http/native/provisioning","environment":{"control_site":marker["control_site"],"runtime":str(runtime)},
            "commands":[{"command":"platform_checks.py","exit_code":0 if all(r["status"]=="PASS" for r in results) else 1}],
            "results":results,"limitations":["Synthetic API smoke; does not establish browser, failure recovery or privilege acceptance."],
            "overall_status":"PASS" if all(r["status"]=="PASS" for r in results) else "FAIL"}
        (evidence/"result.json").write_text(json.dumps(report,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
        if report["overall_status"]!="PASS":raise SystemExit(1)


if __name__ == "__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--runtime",type=Path,required=True)
    parser.add_argument("--evidence",type=Path,required=True)
    args=parser.parse_args()
    main(args.runtime,args.evidence)
