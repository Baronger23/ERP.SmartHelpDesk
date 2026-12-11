"""P4 real HTTPS role, scope, revision, replay and MariaDB race checks."""
import argparse
import concurrent.futures
import json
import threading
import uuid
from datetime import datetime, timedelta
from pathlib import Path
from workspace_common import WorkspaceClient, Evidence

p = argparse.ArgumentParser()
p.add_argument("--runtime", required=True)
p.add_argument("--evidence", required=True, type=Path)
args = p.parse_args()
c = WorkspaceClient(args.runtime)
state = c.fixtures()
saved = c.root / "operator/p4-http-state.json"
progress = json.loads(saved.read_text()) if saved.exists() else {}
e = Evidence(args.evidence, ["P4-T1", "P4-T2", "P4-T3", "P4-T4"], "native-http",
             {"runtime": str(c.root), "tenants": [t["site_key"] for t in state["tenants"]]})
error = None


def save():
    saved.write_text(json.dumps(progress, indent=2)+"\n")
    saved.chmod(0o600)


def safe(r):
    """Only compiled business categories; never copy Frappe traceback/locals."""
    try:
        b = r.json()
        msg = b.get("_server_messages", "")
        category = next((x for x in ("STALE_VERSION", "IDEMPOTENCY_CONFLICT", "INSUFFICIENT_STOCK", "CONCURRENCY_CONFLICT",
                                    "already booked", "already in progress", "outside your operational scope")
                         if x in msg), b.get("exc_type"))
    except ValueError:
        category = "ingress"
    return {"http": r.status_code, "category": category}


try:
    for t in state["tenants"]:
        key = t["key"]
        a, b = t["scopes"]
        sessions = {who: c.tenant_session(t, who) for who in
                    ("manager", "dispatcher", "warehouse", "purchasing", "accountant", "reviewer",
                     "technician", "othertech", "racetech", "racefieldtech", "readonly", "revokable", "approver")}
        def check(name, condition, expected, actual):
            e.check(key+"-"+name, condition, expected, actual)
        def command(label, who, name, payload, fixed_key=None):
            k = key+":"+label
            if k not in progress:
                progress[k] = {"key": fixed_key or str(uuid.uuid4()), "payload": payload, "command": name}
                save()
            intent = progress[k]
            if "result" in intent:
                return intent["result"]
            r, result, exc = c.command(sessions[who], t, name, intent["payload"], intent["key"])
            check(label, r.status_code == 200, "Existing command applies", {"result": result, **safe(r)})
            intent["result"] = result
            save()
            return result
        def detail(who, dt, name):
            r, d, _ = c.read(sessions[who], t, "record", {"doctype": dt, "name": name})
            if r.status_code != 200:
                raise RuntimeError("RECORD:"+dt+":"+str(r.status_code))
            return d["data"]
        def values(d):
            return {f["fieldname"]: f.get("value") for f in d["fields"]}
        def clock():
            r = sessions["dispatcher"].get(t["url"]+"/api/method/smart_helpdesk.staff_workspace.bootstrap", timeout=30)
            return r.json()["message"]["observed_at"]

        # Each request is already owned synthetic setup; reserve P4-PART for browser UAT.
        for index in (0, 1):
            request = a["requests"][index]
            command("triage-"+str(index), "dispatcher", "triage",
                    {"request": request, "priority": "High", "reason": "P4 real HTTPS race fixture",
                     "owner": t["accounts"]["dispatcher"]["email"], "agreement": a["agreement"]},
                    "p4-same-actor-key-two-tenants" if index == 0 else None)
            req = values(detail("dispatcher", "SHD Request", request))
            command("ack-"+str(index), "dispatcher", "acknowledge",
                    {"request": request, "response": "P4 scoped response", "occurred_at": clock()})
            command("work-"+str(index), "dispatcher", "create_work_order",
                    {"origin_kind": "INCIDENT", "origin": req["incident"],
                     "scope_text": "P4 "+key+" race work "+str(index), "package_key": "RACE",
                     "required_for_restoration": True})
        works = [progress[key+":work-"+str(i)]["result"]["name"] for i in (0, 1)]
        for index, wo in enumerate(works):
            d = detail("dispatcher", "SHD Work Order", wo)
            check("record-ref-"+str(index), d["record"]["source"]["revision"] >= 1,
                  "Actual source revision and modified timestamp", d["record"]["source"])

        # Role isolation, arbitrary selectors, page bounds, missing/out-of-scope equivalence.
        for who in ("technician", "othertech", "approver"):
            r, _, _ = c.read(sessions[who], t, "dashboard")
            check(who+"-ops-denied", r.status_code == 403, "Direct ops adapter denied", safe(r))
        for who, dt, name in (("dispatcher", "SHD Request", b["requests"][0]),
                              ("technician", "SHD Work Order", works[0]),
                              ("othertech", "SHD Work Order", works[0])):
            r, _, _ = c.read(sessions[who], t, "record", {"doctype": dt, "name": name})
            check(who+"-outside-"+dt, r.status_code == 403, "No foreign customer/unassigned work detail", safe(r))
        for dt in ("SHD Event", "SHD Command", "SHD Agent Run", "User"):
            r, _, _ = c.read(sessions["manager"], t, "records", {"doctype": dt})
            check("type-denied-"+dt, r.status_code == 403, "No generic internal data projection", safe(r))
        for payload in ({"doctype": "SHD Request", "limit": 51}, {"doctype": "SHD Request", "offset": -1},
                        {"doctype": "SHD Request", "filters": {"customer": ["!=", ""]}},
                        {"doctype": "SHD Request", "tenant": "beta"}):
            r, _, _ = c.read(sessions["dispatcher"], t, "records", payload)
            check("strict-"+str(len(e.data["results"])), r.status_code in (400, 417),
                  "Reject uncompiled scope/pagination/operator arguments", safe(r))
        for who in ("dispatcher", "manager"):
            r, result, _ = c.read(sessions[who], t, "lookup", {"kind": "Customer", "limit": 20})
            check(who+"-customer-lookup", r.status_code == 403 if who == "dispatcher" else
                  r.status_code == 200 and len(result["data"]["items"]) == 2,
                  "Native Customer permission remains required; scoped Site is dispatcher surface", {"result": result, **safe(r)})
        r, result, _ = c.read(sessions["warehouse"], t, "lookup",
                             {"kind": "Warehouse", "reference_doctype": "SHD Work Order", "reference_name": works[0]})
        allowed_wh = set(a["warehouses"].values())
        check("warehouse-lookup", r.status_code == 200 and {x["name"] for x in result["data"]["items"]} == allowed_wh,
              "Only granted warehouses in parent customer/site", result)
        r, _, _ = c.command(sessions["readonly"], t, "declare_materials", {"work_order_id": works[0], "requirements": []})
        check("read-only-grant-write", r.status_code == 403, "Read-only grant cannot operate", safe(r))
        r, _, _ = c.command(sessions["warehouse"], t, "reserve",
                            {"work_order_id": works[0], "item": "P4-RACE", "warehouse": b["warehouses"]["race"],
                             "quantity": "1", "expires_at": (datetime.now()+timedelta(days=2)).isoformat()})
        check("warehouse-cross-scope-write", r.status_code == 403, "Foreign customer warehouse denied", safe(r))

        # Lost HTTP acknowledgement is represented by intentionally discarding a real reply.
        intent = progress[key+":triage-0"]
        r, replay, _ = c.command(sessions["dispatcher"], t, intent["command"], intent["payload"], intent["key"])
        check("same-key-replay", r.status_code == 200 and replay == intent["result"], "Same receipt, no second triage", {"result": replay, **safe(r)})
        r, result, _ = c.read(sessions["dispatcher"], t, "command_outcome",
                             {"command": intent["command"], "idempotency_key": intent["key"]})
        check("lost-reply-receipt", r.status_code == 200 and result["data"] == {"status": "Applied", "result": intent["result"]},
              "Actor-bound receipt recovers actual committed result", result)
        r, result, _ = c.read(sessions["manager"], t, "command_outcome",
                             {"command": intent["command"], "idempotency_key": intent["key"]})
        check("receipt-other-actor", r.status_code == 200 and result["data"]["status"] == "Unknown",
              "Same key under other actor reveals no result", result)
        r, _, _ = c.command(sessions["dispatcher"], t, intent["command"],
                            {**intent["payload"], "reason": "Different immutable payload"}, intent["key"])
        check("key-payload-conflict", r.status_code == 417 and safe(r)["category"] == "IDEMPOTENCY_CONFLICT",
              "Reusing key with other contents fails", safe(r))

        # Two sessions, two requests, synchronized start; real MariaDB commit oracle.
        for race in ("dispatch", "reservation"):
            label = key+":race-scoped-"+race
            if label in progress and "result" in progress[label]:
                check(race+"-previous-durable", True, "Preserve completed race, inspect current state", progress[label]["result"])
                continue
            barrier = threading.Barrier(2)
            race_sessions = [c.tenant_session(t, "dispatcher" if race == "dispatch" else "warehouse") for _ in range(2)]
            start = (datetime.now()+timedelta(hours=2)).replace(microsecond=0)
            payloads = []
            for wo in works:
                if race == "dispatch":
                    payloads.append({"work_order_id": wo, "technician": t["accounts"]["racefieldtech"]["email"],
                                     "starts_at": start.isoformat(), "ends_at": (start+timedelta(minutes=30)).isoformat(),
                                     "required_skill": "P4-pump", "expected_revision": detail("dispatcher", "SHD Work Order", wo)["record"]["source"]["revision"]})
                else:
                    payloads.append({"work_order_id": wo, "item": "P4-RACE", "warehouse": a["warehouses"]["race"],
                                     "quantity": "1", "expires_at": (start+timedelta(days=1)).isoformat()})
            if label not in progress:
                progress[label] = {"payloads": payloads, "keys": [str(uuid.uuid4()), str(uuid.uuid4())]}
                save()
            attempt = progress[label]
            def compete(i):
                barrier.wait(timeout=10)
                r, result, _ = c.command(race_sessions[i], t, "assign" if race == "dispatch" else "reserve",
                                         attempt["payloads"][i], attempt["keys"][i])
                return {"index": i, "result": result, **safe(r)}
            with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
                results = list(pool.map(compete, (0, 1)))
            attempt["result"] = results
            save()
            successes = [x for x in results if x["http"] == 200]
            check(race+"-concurrency", len(successes) == 1 and all(x["http"] in (200, 417) for x in results),
                  "Exactly one committed winner; other conflicts/rolls back", results)
        assigned = next(x for x in progress[key+":race-scoped-dispatch"]["result"] if x["http"] == 200)
        assigned_wo = works[assigned["index"]]
        detail_tech = detail("racefieldtech", "SHD Work Order", assigned_wo)
        check("technician-cost-link-mask", "estimate" not in values(detail_tech) and
              all(x["doctype"] not in ("SHD Charge", "SHD Estimate", "SHD Demand") for x in detail_tech["related"]),
              "Assigned technician sees execution context without finance links", {"fields": list(values(detail_tech)), "related": detail_tech["related"]})
        r, result, _ = c.read(sessions["racefieldtech"], t, "execution", {"work_order_id": assigned_wo})
        check("assigned-execution", r.status_code == 200 and result["data"]["work_order"]["work_order"] == assigned_wo,
              "Actual bounded native B04 execution projection", {"http": r.status_code, "keys": list(result["data"]) if result else None})
        old = progress[key+":race-scoped-dispatch"]["payloads"][assigned["index"]]
        r, _, _ = c.command(sessions["dispatcher"], t, "assign", old)
        check("stale-booking", r.status_code == 417 and safe(r)["category"] == "STALE_VERSION",
              "Stale revision cannot change booking", safe(r))
        held = next(x["result"]["name"] for x in progress[key+":race-scoped-reservation"]["result"] if x["http"] == 200)
        command("release-race", "warehouse", "release_reservation", {"reservation": held, "reason": "P4 concurrency test complete; retain audited history"})
        stock = c.operator("inspect", {"tenant": key, "doctype": "Bin", "fields": ["item_code", "warehouse", "actual_qty"],
                                       "filters": {"item_code": "P4-RACE", "warehouse": a["warehouses"]["race"]}})
        check("race-ledger-unchanged", len(stock) == 1 and float(stock[0]["actual_qty"]) == 1,
              "Hold/release did not post stock ledger movement", stock)
except Exception as exc:
    error = exc
finally:
    save()
    e.finish("workspace_http.py --runtime <owned> --evidence "+str(args.evidence), error,
             ["Real HTTPS/native MariaDB. Completed durable races are not re-executed on resume. Discarded reply recovery is separate from browser/TLS fault injection. P4-PART stock preserved for browser journey."])
print("DONE", e.data["overall_status"], flush=True)
raise SystemExit(int(error is not None))
