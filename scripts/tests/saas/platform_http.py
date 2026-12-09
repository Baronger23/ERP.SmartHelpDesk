"""Control Plane contracts against concurrent native HTTP workers and MariaDB."""
import argparse
import concurrent.futures
import json
import uuid
from datetime import datetime, timezone
from pathlib import Path
from platform_client import PlatformClient

parser = argparse.ArgumentParser()
parser.add_argument("--runtime", type=Path, required=True)
parser.add_argument("--evidence", type=Path, required=True)
args = parser.parse_args()
args.evidence.mkdir(parents=True, exist_ok=False)
c = PlatformClient(args.runtime)
results = []

def check(name, condition, actual):
    results.append({"test_id": name, "status": "PASS" if condition else "FAIL", "actual": actual})
    print(name, results[-1]["status"], flush=True)

def registration(slug):
    return {"slug": slug, "display_name": "Dong Tam Synthetic " + slug[-5:], "region": "local", "profile": "vn-vnd-1"}

try:
    owner, other, admin, guest = [c.session(x) for x in ("owner", "other", "admin", None)]
    code, _, _ = c.rpc(guest, "list_tenants")
    check("P2-HTTP-guest-denied", code in {401, 403}, code)
    payload, key = registration("dong-tam-" + uuid.uuid4().hex[:7]), str(uuid.uuid4())
    parallel = [c.session("owner") for _ in range(3)]
    def send(session): return c.rpc(session, "request_tenant", {"payload": payload, "idempotency_key": key}, True)
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as executor:
        submitted = list(executor.map(send, parallel))
    ids = [data.get("tenant_id") if data else None for status, data, error in submitted]
    check("P2-HTTP-concurrent-same-key", all(x[0] == 201 for x in submitted) and len(set(ids)) == 1 and bool(ids[0]), {"statuses": [x[0] for x in submitted], "ids": ids})
    if not ids[0]: raise RuntimeError("Concurrent registration failed")
    tenant_id = ids[0]
    status, _, error = c.rpc(owner, "request_tenant", {"payload": {**payload, "display_name": "Changed intent"}, "idempotency_key": key}, True)
    check("P2-HTTP-idempotency-conflict", status == 409 and error["code"] == "IDEMPOTENCY_CONFLICT", {"http": status, "error": error})
    collision = registration("collision-" + uuid.uuid4().hex[:7])
    def collide(session): return c.rpc(session, "request_tenant", {"payload": collision, "idempotency_key": str(uuid.uuid4())}, True)
    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as executor:
        raced = list(executor.map(collide, [owner, other]))
    check("P2-HTTP-slug-reservation", sorted(x[0] for x in raced) == [201, 409], {"statuses": [x[0] for x in raced]})
    fixture = {"tenant_id": tenant_id, "slug": payload["slug"], "collision_id": next(x[1]["tenant_id"] for x in raced if x[0] == 201)}
    (args.evidence / "fixture.json").write_text(json.dumps(fixture, indent=2) + "\n", encoding="utf-8")
    for index, slug in enumerate(("ais;touch-owned", "../outside", "admin", "trailing-", "UPPER", "xx")):
        status, _, error = c.rpc(owner, "request_tenant", {"payload": registration(slug), "idempotency_key": str(uuid.uuid4())}, True)
        check("P2-HTTP-slug-injection-" + str(index), status == 400 and error["code"] == "INVALID_SLUG", {"http": status, "error": error})
    requested = c.tenant(admin, tenant_id)
    for kind in ("confirm", "activate", "suspend", "resume", "renew", "decommission", "retry", "inspect", "adopt"):
        status, _, error = c.rpc(owner, "request_operation", {"payload": {"tenant_id": tenant_id, "kind": kind, "expected_version": requested["version"], "reason": "Unauthorized synthetic check"}, "idempotency_key": str(uuid.uuid4())}, True)
        check("P2-HTTP-owner-deny-" + kind, status == 403, {"http": status, "error": error})
    status, _, error = c.action(admin, tenant_id, "activate")
    check("P2-HTTP-activation-before-ready", status == 409 and error["code"] == "INVALID_TRANSITION", {"http": status, "error": error})
    check("P2-HTTP-denial-no-transition", c.tenant(admin, tenant_id)["version"] == requested["version"], c.tenant(admin, tenant_id))
    status, _, _ = c.rpc(other, "get_tenant", {"tenant_id": tenant_id})
    check("P2-HTTP-other-owner-id", status == 404, status)
    resource = c.base + "/api/resource/Platform Tenant"
    response = owner.get(resource, params={"fields": json.dumps(["name", "principal"]), "limit_page_length": 100}, timeout=30)
    rows = response.json().get("data", [])
    check("P2-HTTP-native-list-positive-and-scope", response.status_code == 200 and any(row["name"] == tenant_id for row in rows) and all(row["principal"] == c.credentials["owner"] for row in rows), {"http": response.status_code, "rows": rows})
    response = other.get(resource + "/" + tenant_id, timeout=30)
    check("P2-HTTP-native-cross-owner-denied", response.status_code in {403, 404}, response.status_code)
    response = owner.put(resource + "/" + tenant_id, json={"lifecycle": "Active"}, timeout=30)
    check("P2-HTTP-native-owner-write-denied", response.status_code == 403 and c.tenant(admin, tenant_id)["version"] == requested["version"], response.status_code)
    response = admin.put(resource + "/" + tenant_id, json={"lifecycle": "Active"}, timeout=30)
    check("P2-HTTP-native-admin-command-only", response.status_code == 403, response.status_code)
    token = owner.headers.pop("X-Frappe-CSRF-Token")
    response = owner.post(c.base + "/api/method/shd_platform.api.v1.request_tenant", json={"payload": registration("csrf-" + uuid.uuid4().hex[:7]), "idempotency_key": str(uuid.uuid4())}, timeout=30)
    check("P2-HTTP-csrf-denied", response.status_code in {400, 403}, {"http": response.status_code, "traceback_present": "exc" in response.json()})
    owner.headers["X-Frappe-CSRF-Token"] = token
    status, data, _ = c.rpc(owner, "list_tenants", {"limit": 1})
    check("P2-HTTP-page-positive", status == 200 and len(data["items"]) == 1 and bool(data["next_cursor"]), {"http": status, "count": len(data["items"]), "has_cursor": bool(data["next_cursor"])})
    cursor = data["next_cursor"]
    status, page, error = c.rpc(owner, "list_tenants", {"limit": 1, "cursor": cursor})
    check("P2-HTTP-next-page-scoped", status == 200 and len(page["items"]) == 1 and page["items"][0]["owner"] == c.credentials["owner"], {"http": status, "error": error})
    status, _, error = c.rpc(other, "list_tenants", {"limit": 1, "cursor": cursor})
    check("P2-HTTP-cursor-cross-principal-denied", status == 400 and error["code"] == "INVALID_CURSOR", {"http": status, "error": error})
    status, _, error = c.rpc(owner, "list_tenants", {"limit": 1, "cursor": cursor + "0"})
    check("P2-HTTP-cursor-tamper-denied", status == 400 and error["code"] == "INVALID_CURSOR", {"http": status, "error": error})
    for field in ("plan", "price", "features", "shell"):
        status, _, error = c.rpc(admin, "request_tenant", {"payload": {**registration("invalid-" + uuid.uuid4().hex[:7]), field: "unsupported"}, "idempotency_key": str(uuid.uuid4())}, True)
        check("P2-HTTP-single-product-schema-" + field, status == 400 and error["code"] == "INVALID_SCHEMA", {"http": status, "error": error})
    status, data, _ = c.rpc(owner, "get_usage", {"tenant_id": tenant_id})
    check("P2-HTTP-operational-usage", status == 200 and data["billing_mode"] == "manual_activation" and data["price"] is None, data)
    # Invalid bounded requests exercise the real per-principal Redis limiter
    # without creating tenants, operations or synthetic commercial settings.
    limited = False
    for _ in range(122):
        status, _, error = c.rpc(other, "request_tenant", {"payload": registration("bad"+"/"), "idempotency_key": str(uuid.uuid4())}, True)
        if status == 429:
            limited = error["code"] == "RATE_LIMITED"
            break
    check("P2-HTTP-technical-rate-limit", limited, {"http": status, "error": error})
except Exception as error:
    results.append({"test_id": "runner", "status": "FAIL", "actual": type(error).__name__ + ": " + str(error)[:200]})
finally:
    c.close()
    report = {"run_id": args.evidence.name, "finished_at": datetime.now(timezone.utc).isoformat(), "task_ids": ["P2-T1", "P2-T3", "P2-T4"],
        "layer": "https/native-permissions/concurrency", "environment": {"control_site": c.marker["control_site"]},
        "commands": [{"command": "platform_http.py", "exit_code": int(any(r["status"] == "FAIL" for r in results))}],
        "results": results, "limitations": ["Native HTTP contracts; browser, Data Plane and fault recovery recorded separately."],
        "overall_status": "FAIL" if any(r["status"] == "FAIL" for r in results) else "PASS"}
    (args.evidence / "result.json").write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
raise SystemExit(report["commands"][0]["exit_code"])
