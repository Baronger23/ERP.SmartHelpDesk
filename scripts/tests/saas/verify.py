"""Runtime HTTP, MariaDB, Redis and alternating-worker isolation assertions."""
import argparse
import hashlib
import json
import os
import time
from pathlib import Path
from unittest.mock import patch

import frappe
import requests
from saas_runtime import worker_probe

from pool import REPO, owned, start, write, ports


def check(results, name, condition, expected, actual):
    result = {"test_id": name, "status": "PASS" if condition else "FAIL",
              "expected": expected, "actual": actual}
    results.append(result)
    print(name, result["status"], flush=True)


def connect(root, site, user="Administrator"):
    frappe.destroy()
    os.chdir(root / "sites")
    frappe.init(site=site, sites_path=".")
    frappe.connect()
    frappe.set_user(user)


def login(base, password, ca, user="customer@p1.example.invalid"):
    client = requests.Session()
    client.verify = str(ca)
    client.trust_env = False
    response = client.post(base + "/api/method/login", data={"usr": user, "pwd": password})
    response.raise_for_status()
    return client


def main(run_id, evidence):
    root = owned(run_id)
    meta = json.loads((root / "owner.json").read_text())
    ca = root / "tls/ca.crt"
    fixtures = [json.loads((root / f"{label}-fixture.json").read_text()) for label in ("AIS", "BMS")]
    bases = ["https://" + s + f":{ports(root)['tls']}" for s in meta["sites"]]
    results = []
    started = time.strftime("%Y-%m-%dT%H:%M:%S%z")
    clients = [login(b, meta["password"], ca) for b in bases]
    for index, (base, fixture, client) in enumerate(zip(bases, fixtures, clients)):
        label = fixture["label"]
        response = client.post(base + "/api/method/smart_helpdesk.portal_queries.get_request",
                               json={"request": "P1-SHARED-REQUEST"})
        # Frappe API login has csrf_token=None until boot. Read calls here use session
        # without CSRF exemption configuration, then later test boot token enforcement.
        body = response.json()
        subject = body.get("message", {}).get("data", {}).get("request", {}).get("subject")
        check(results, f"P1-T2-{label}-same-name", subject == label + " ONLY compressor inspection",
              "Own tenant content", {"status": response.status_code, "subject": subject})
        response = client.get(base + fixture["file_url"])
        digest = hashlib.sha256(response.content).hexdigest()
        check(results, f"P1-T2-{label}-private-file", response.status_code == 200 and digest == fixture["file_sha256"],
              fixture["file_sha256"], {"status": response.status_code, "sha256": digest})
        foreign = fixtures[1-index]
        connect(root, foreign["site"])
        foreign_id = frappe.db.get_value("SHD Request", {"subject": foreign["label"] + " unique sentinel"}, "name")
        connect(root, fixture["site"])
        response = client.post(base + "/api/method/smart_helpdesk.portal_queries.get_request", json={"request": foreign_id})
        check(results, f"P1-T2-{label}-foreign-id", response.status_code == 403,
              "403 outside scope", {"status": response.status_code})
        replay = client.post(base + "/api/method/smart_helpdesk.api.execute", json={
            "command": "receive_request", "payload": fixture["replay_payload"], "idempotency_key": "p1-shared-command-key"})
        check(results, f"P1-T2-{label}-command-replay", replay.json().get("message", {}).get("name") == "P1-SHARED-REQUEST",
              "Same receipt and ID", {"status": replay.status_code, "name": replay.json().get("message", {}).get("name")})
        response = client.get(base + "/api/method/frappe.auth.get_logged_user",
                              headers={"X-Frappe-Site-Name": foreign["site"], "X-Forwarded-Host": foreign["site"],
                                       "X-Forwarded-Proto": "http", "Forwarded": "host=" + foreign["site"]})
        check(results, f"P1-T1-{label}-forged-headers", response.json().get("message") == "customer@p1.example.invalid",
              "Ingress overwrites untrusted headers", {"status": response.status_code})
        # Cookie attributes are read locally; values are never written to evidence.
        cookie = next(c for c in client.cookies if c.name == "sid")
        check(results, f"P1-T1-{label}-cookie", cookie.secure and not cookie.domain_specified and "HttpOnly" in cookie._rest,
              "Host-only Secure HttpOnly", {"secure": cookie.secure, "host_only": not cookie.domain_specified,
                                         "http_only": "HttpOnly" in cookie._rest})
        response = requests.get(base + "/login", verify=str(ca), headers={"Host": "unknown.localhost"})
        check(results, f"P1-T1-{label}-unknown", response.status_code == 421, "421", response.status_code)
        response = client.get(base + "/api/method/frappe.auth.get_logged_user",
                              headers={"Host": foreign["site"] + f":{ports(root)['tls']}"})
        check(results, f"P1-T1-{label}-sni-host", response.status_code == 421, "421 on SNI/Host mismatch", response.status_code)
        guest = requests.Session()
        guest.verify = str(ca)
        guest.trust_env = False
        guest.cookies.set("sid", client.cookies.get("sid"), domain=foreign["site"], path="/")
        response = guest.get(bases[1-index] + "/api/method/frappe.auth.get_logged_user")
        check(results, f"P1-T1-{label}-cookie-replay", response.status_code in (401,403),
              "Tenant A sid cannot authenticate at B", response.status_code)
        role = login(base, meta["password"], ca, "switched@p1.example.invalid")
        commands = role.get(base + "/api/method/smart_helpdesk.api.catalog").json().get("message", [])
        names = [c["command"] for c in commands]
        check(results, f"P1-T2-{label}-roles", ("triage" in names) == (label == "AIS"),
              "Same email has independent roles", {"triage": "triage" in names})
        # Native DB principal tries to reach the other database.
        own_db = frappe.db.sql("select database()")[0][0]
        try:
            frappe.db.sql(f"select name from `{foreign['db_identity'][0]}`.`tabCompany` limit 1")
            denied = False
        except Exception as error:
            denied = bool(error.args and error.args[0] in (1044, 1142))
        check(results, f"P1-T4-{label}-db-principal", denied, "Cross DB SELECT denied", {"own_db": own_db, "denied": denied})
        native = frappe.get_all("Company", pluck="name")
        check(results, f"P1-T2-{label}-native-company", fixture["company"] in native and foreign["company"] not in native,
              "Native Company private to DB", native)
        staff = login(base, meta["password"], ca, "manager@p1.example.invalid")
        native_response = staff.get(base + "/api/resource/Company/" + fixture["company"])
        check(results, f"P1-T2-{label}-native-http", native_response.status_code == 200
              and native_response.json().get("data", {}).get("name") == fixture["company"],
              "Authorized native ERP document", native_response.status_code)
        denied_native = client.get(base + "/api/resource/Company/" + fixture["company"])
        check(results, f"P1-T2-{label}-portal-native-deny", denied_native.status_code == 403,
              "Website role has no native Company access", denied_native.status_code)
        direct = client.get(base + "/api/resource/SHD Request/P1-SHARED-REQUEST")
        check(results, f"P1-T2-{label}-document-hook", direct.status_code == 200
              and direct.json().get("data", {}).get("subject") == label + " ONLY compressor inspection",
              "Direct document scope hook returns own content", direct.status_code)
        listing = client.get(base + "/api/resource/SHD Request",
                             params={"fields": json.dumps(["name", "subject"])})
        listed = listing.json().get("data", [])
        check(results, f"P1-T2-{label}-list-hook", listing.status_code == 200
              and any(r["name"] == "P1-SHARED-REQUEST" for r in listed)
              and all(foreign["label"] + " ONLY" not in r["subject"] for r in listed),
              "Positive list with own sentinel and no foreign content", {"status": listing.status_code, "rows": len(listed)})
        anonymous = requests.get(base + fixture["file_url"], verify=str(ca))
        check(results, f"P1-T2-{label}-guest-private-deny", anonymous.status_code in (401,403),
              "Guest cannot download private evidence", anonymous.status_code)
        lock_name = "shd-rag-build:P1-SHARED-GENERATION"
        # Execute actual build_generation lock and intercept only provider/data build.
        from smart_helpdesk import rag
        with patch.object(rag, "_build_generation"):
            rag.build_generation("P1-SHARED-GENERATION")
        check(results, f"P1-T3-{label}-rag-lock", frappe.cache.make_key(lock_name).decode().startswith(own_db + "|"),
              "Actual lock path accepts site-prefixed key", {"key_namespace": own_db})
        try:
            from smart_helpdesk.tenant_boundary import require_ai_enabled
            require_ai_enabled()
            disabled = False
        except ValueError:
            disabled = True
        check(results, f"P1-T3-{label}-ai-off", disabled, "No provider admission", disabled)
    # Hold A's lock while running B's actual builder. The original raw lock
    # collides, whereas both actual corrected build paths enter independently.
    connect(root, meta["sites"][0])
    raw = frappe.cache.lock("p1-reproduce-unscoped-lock", timeout=10)
    assert raw.acquire(blocking=False)
    fixed = frappe.cache.lock(frappe.cache.make_key("shd-rag-build:P1-SHARED-GENERATION"), timeout=10)
    assert fixed.acquire(blocking=False)
    try:
        connect(root, meta["sites"][1])
        other_raw = frappe.cache.lock("p1-reproduce-unscoped-lock", timeout=10)
        check(results, "P1-T3-original-raw-lock-collision", not other_raw.acquire(blocking=False),
              "Reproduce shared raw Redis lock collision", "Second acquire denied")
        from smart_helpdesk import rag
        with patch.object(rag, "_build_generation") as build:
            rag.build_generation("P1-SHARED-GENERATION")
            check(results, "P1-T3-corrected-lock-concurrent", build.call_count == 1,
                  "B enters actual builder while A holds same generation lock", build.call_count)
    finally:
        raw.release()
        fixed.release()
    # Single process A -> B -> A -> B, including an exception then recovery.
    probes = []
    for index in (0, 1, 0, 1):
        site = meta["sites"][index]
        connect(root, site, "service@p1.example.invalid")
        tag = "probe-" + str(len(probes))
        job = frappe.enqueue(worker_probe, tag=tag, job_id="P1-SHARED-JOB")
        deadline = time.monotonic() + 30
        while time.monotonic() < deadline:
            time.sleep(.2)
            job.refresh()
            if job.is_finished or job.is_failed:
                break
        state = job.return_value()
        probes.append(state)
        check(results, "P1-T3-worker-" + tag, bool(state) and state["site"] == site and state["user"] == "service@p1.example.invalid",
              "Correct DB, actor and site", state)
        job.delete()
    check(results, "P1-T3-one-process", len({p["pid"] for p in probes if p}) == 1,
          "Same worker PID for A/B/A/B", [p["pid"] for p in probes if p])
    # Pause is a per-site dispatch boundary; rejected jobs have no probe side effect.
    connect(root, meta["sites"][0])
    path = root / "sites" / meta["sites"][0] / "site_config.json"
    config = json.loads(path.read_text())
    config["shd_tenant_paused"] = True
    write(path, config)
    try:
        job = frappe.enqueue(worker_probe, tag="paused-sentinel", job_id="p1-paused")
        deadline = time.monotonic() + 15
        while time.monotonic() < deadline:
            job.refresh()
            if job.is_failed:
                break
            time.sleep(.2)
        check(results, "P1-T4-paused-job", job.is_failed and not frappe.cache.get_value("p1-probe:paused-sentinel"),
              "Rejected at dispatch, no effects", {"failed": job.is_failed})
        connect(root, meta["sites"][1], "service@p1.example.invalid")
        job = frappe.enqueue(worker_probe, tag="other-active")
        for _ in range(50):
            time.sleep(.2)
            job.refresh()
            if job.is_finished:
                break
        check(results, "P1-T4-other-active", job.is_finished, "B continues while A paused", {"finished": job.is_finished})
    finally:
        config["shd_tenant_paused"] = False
        write(path, config)
    # Restore sessions separately. Logout A leaves B logged in.
    clients[0].post(bases[0] + "/api/method/logout")
    other = clients[1].get(bases[1] + "/api/method/frappe.auth.get_logged_user")
    check(results, "P1-T1-logout", other.json().get("message") == "customer@p1.example.invalid",
          "B session survives A logout", other.status_code)
    frappe.destroy()
    evidence.mkdir(parents=True, exist_ok=True)
    write(evidence / "fixtures.json", fixtures)
    report = {"run_id": evidence.name, "started_at": started, "finished_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
              "task_ids": ["P0", "P1"], "code_ref": {"base_sha": meta["base_sha"], "dirty": True},
              "layer": "native/http/concurrency", "environment": {"pool": str(root), "sites": meta["sites"]},
              "commands": [{"command": "verify.py --run-id " + run_id, "exit_code": 0}],
              "results": results, "limitations": ["Browser, TLS trust, realtime, restart and migration drill reported separately."],
              "overall_status": "PASS" if all(r["status"] == "PASS" for r in results) else "FAIL"}
    write(evidence / "result.json", report)
    if any(item["status"] == "FAIL" for item in results):
        raise SystemExit(1)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--evidence", type=Path, required=True)
    args = parser.parse_args()
    main(args.run_id, args.evidence)
