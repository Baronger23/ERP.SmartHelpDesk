"""Non-destructive migration checks and owned-process recovery drills."""
import argparse
import io
import json
import os
import signal
import subprocess
import tarfile
import time
from datetime import datetime, timezone
from pathlib import Path

import frappe

from pool import REPO, command, owned, start, write
from saas_runtime import worker_probe
from verify import check, connect


def wait(job):
    for _ in range(100):
        time.sleep(.1)
        job.refresh()
        if job.is_finished or job.is_failed:
            return job.return_value()


def fingerprint(root, site, target, baseline=None):
    args = [root / "env/bin/python", REPO / "scripts/tests/check_upgrade.py", "--site", site]
    args += ["--capture", target] if baseline is None else ["--compare", baseline, "--output", target]
    command(args, root / "sites", root / ("logs/" + target.stem + ".txt"))


def check_worker_idle(root, meta, results):
    # A complete 45-second dequeue cycle must time out inside Redis's socket
    # timeout, heartbeat, then accept both sites on the same worker process.
    from frappe.utils.background_jobs import get_queue
    connect(root, meta["sites"][0], "service@p1.example.invalid")
    first = wait(frappe.enqueue(worker_probe, tag="before-idle"))
    connection = get_queue("default").connection
    identity = json.loads((root / "worker-state.json").read_text())
    worker_key = "rq:worker:" + identity["name"]
    heartbeat_before = connection.hget(worker_key, "last_heartbeat")
    started = time.monotonic()
    time.sleep(50)
    heartbeat_after = connection.hget(worker_key, "last_heartbeat")
    states = []
    for site in meta["sites"]:
        connect(root, site, "service@p1.example.invalid")
        states.append(wait(frappe.enqueue(worker_probe, tag="after-idle")))
    check(results, "P1-T3-idle-worker", bool(first) and all(
          state and state["site"] == site and state["pid"] == first["pid"]
          and state["user"] == "service@p1.example.invalid"
          for site, state in zip(meta["sites"], states))
          and heartbeat_before != heartbeat_after,
          "Idle dequeue renews heartbeat and the same PID executes A and B",
          {"idle_seconds": round(time.monotonic() - started, 3),
           "heartbeat_renewed": heartbeat_before != heartbeat_after,
           "states": states})


def check_scheduler(root, meta, results):
    # Native scheduler test exercises Frappe admission with a real SHD job only.
    from frappe.utils.scheduler import enqueue_events_for_site
    nonce = datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S")
    plan_ids = []
    for index, site in enumerate(meta["sites"]):
        connect(root, site)
        from smart_helpdesk.api import execute
        fixture = json.loads((root / (("AIS" if index == 0 else "BMS") + "-fixture.json")).read_text())
        plan = execute("register", {"record_type": "SHD PM Plan", "values": {
            **fixture["scope"], "equipment": "P1-SHARED-EQUIPMENT",
            "checklist": [{"key": "pressure", "unit": "bar"}],
            "first_due": str(datetime.now().date()), "interval_days": 30,
            "service_owner": "service@p1.example.invalid"}}, "p1-scheduler-plan-" + nonce)
        execute("activate", {"record_type": "SHD PM Plan", "name": plan["name"]}, "p1-scheduler-activate-" + nonce)
        plan_ids.append(plan["name"])
        frappe.db.set_single_value("System Settings", "enable_scheduler", 1)
        frappe.db.set_value("Scheduled Job Type", {"method": ["!=", "smart_helpdesk.tasks.generate_due_pm"]}, "stopped", 1)
        frappe.db.set_value("Scheduled Job Type", {"method": "smart_helpdesk.tasks.generate_due_pm"}, "last_execution", "2026-01-01 00:00:00")
        frappe.db.commit()
        config_path = root / "sites" / site / "site_config.json"
        config = json.loads(config_path.read_text())
        config["pause_scheduler"] = bool(index == 0)
        write(config_path, config)
        frappe.destroy()
        enqueue_events_for_site(site)
        connect(root, site)
        for _ in range(50 if index else 1):
            frappe.db.commit()
            generated = frappe.db.count("SHD PM Occurrence", {"plan": plan["name"]})
            if generated:
                break
            time.sleep(.2)
        check(results, f"P1-T4-scheduler-{'paused' if index == 0 else 'active'}", generated == index,
              "Paused A creates zero occurrences; active B creates exactly one", {"occurrences": generated})
        if index == 1:
            actor = frappe.db.get_value("SHD Event", {"aggregate_type": "SHD PM Occurrence",
                        "event_type": "Created", "site": "P1-SHARED-SITE"}, "actor")
            check(results, "P1-T4-service-identity", actor == "service@p1.example.invalid",
                  "Named scheduler identity owns domain event", actor)
        config["pause_scheduler"] = True
        write(config_path, config)
    site = meta["sites"][0]
    path = root / "sites" / site / "site_config.json"
    config = json.loads(path.read_text())
    config["pause_scheduler"] = False
    write(path, config)
    frappe.destroy()
    enqueue_events_for_site(site)
    connect(root, site)
    for _ in range(50):
        frappe.db.commit()
        resumed = frappe.db.count("SHD PM Occurrence", {"plan": plan_ids[0]})
        if resumed:
            break
        time.sleep(.2)
    from smart_helpdesk.tasks import generate_due_pm
    replay = generate_due_pm()
    frappe.db.commit()
    check(results, "P1-T4-scheduler-resume", resumed == 1 and replay["created"] == 0,
          "A resumes with exactly one occurrence; repeated cycle creates zero", {"occurrences": resumed, "replay_created": replay["created"]})
    config["pause_scheduler"] = True
    write(path, config)


def main(run_id, evidence, scheduler_only=False, worker_idle_only=False):
    root = owned(run_id)
    meta = json.loads((root / "owner.json").read_text())
    evidence.mkdir(parents=True, exist_ok=True)
    os.environ["FRAPPE_BENCH_ROOT"] = str(root)
    started = datetime.now(timezone.utc).isoformat()
    results = []
    if scheduler_only or worker_idle_only:
        if scheduler_only:
            check_scheduler(root, meta, results)
        else:
            check_worker_idle(root, meta, results)
        frappe.destroy()
        write(evidence / "result.json", {"run_id": evidence.name, "started_at": started,
              "finished_at": datetime.now(timezone.utc).isoformat(), "task_ids": ["P1"], "layer": "native/queue",
              "code_ref": {"base_sha": meta["base_sha"], "dirty": True}, "environment": {"sites": meta["sites"]},
              "commands": [{"command": "operations.py " + (
                  "--scheduler-only" if scheduler_only else "--worker-idle-only"), "exit_code": 0}],
              "results": results, "limitations": [],
              "overall_status": "PASS" if all(r["status"] == "PASS" for r in results) else "FAIL"})
        if any(item["status"] == "FAIL" for item in results):
            raise SystemExit(1)
        return
    bench = str(Path.home() / ".local/bin/bench")
    # Migration checks retain fixture data. The source/target are both owned sites.
    for label, site in zip(("AIS", "BMS"), meta["sites"]):
        before = evidence / (label + "-before.json")
        fingerprint(root, site, before)
        for attempt in (1, 2):
            command([bench, "--site", site, "migrate"], root, root / f"logs/{label}-preserve-{attempt}.txt")
        fingerprint(root, site, evidence / (label + "-after.json"), before)
        connect(root, site)
        indexes = frappe.db.sql("show index from `tabSHD Work Order`", as_dict=True)
        fields = frappe.get_all("Custom Field", filters={"dt": "Stock Entry"}, pluck="fieldname")
        check(results, f"P1-T4-{label}-migrate-rerun", all(c["success"] for c in json.loads((evidence / (label + "-after.json")).read_text())["checks"]),
              "SHD row hashes preserved after two migrations", {"tables": len(json.loads(before.read_text())["tables"])})
        check(results, f"P1-T4-{label}-native-schema", "custom_shd_work_order" in fields and
              any(r["Non_unique"] == 0 and r["Column_name"] == "package_key" for r in indexes),
              "Native fields and composite unique constraint present", {"fields": fields})
    # Upgrade a baseline synthetic DB with the exact current HEAD app sources.
    legacy = root / "legacy-source"
    if not legacy.exists():
        legacy.mkdir()
        data = subprocess.check_output(["git", "archive", meta["base_sha"], "apps/smart_helpdesk"], cwd=REPO)
        with tarfile.open(fileobj=io.BytesIO(data)) as archive:
            archive.extractall(legacy, filter="data")
    site = "shd-test.p1-" + run_id + "-regression.localhost"
    baseline = evidence / "legacy-before.json"
    env = {**os.environ, "PYTHONPATH": str(legacy / "apps/smart_helpdesk")}
    old = subprocess.run([root / "env/bin/python", "-m", "frappe.utils.bench_helper", "frappe",
                          "--site", site, "migrate"], cwd=root / "sites", env=env, capture_output=True, text=True)
    (root / "logs/legacy-migrate-private.txt").write_text(old.stdout + old.stderr)
    if old.returncode:
        raise RuntimeError("Legacy baseline migration failed")
    fingerprint(root, site, baseline)
    command([bench, "--site", site, "migrate"], root, root / "logs/legacy-upgrade-private.txt")
    fingerprint(root, site, evidence / "legacy-after.json", baseline)
    check(results, "P1-T4-baseline-upgrade", all(c["success"] for c in json.loads((evidence / "legacy-after.json").read_text())["checks"]),
          "HEAD baseline snapshot data preserved on current migration", {"source_sha": meta["base_sha"], "site": site})
    check_scheduler(root, meta, results)
    # Actual worker failure followed by B success on the same non-forking PID.
    connect(root, meta["sites"][0], "service@p1.example.invalid")
    bad = frappe.enqueue(worker_probe, tag="expected-failure", fail=True)
    wait(bad)
    check(results, "P1-T3-error-path", bad.is_failed, "Synthetic worker exception recorded", bad.is_failed)
    connect(root, meta["sites"][1], "service@p1.example.invalid")
    good = frappe.enqueue(worker_probe, tag="after-failure")
    state = wait(good)
    check(results, "P1-T3-error-recovery", bool(state) and state["site"] == meta["sites"][1],
          "B runs with B actor/DB after A exception", state)
    # Persist a queued job, stop only this run's Redis/worker and restart both.
    persisted = None
    for name in ("worker", "cache", "queue"):
        p = root / (name + ".pid")
        pid = int(p.read_text())
        if Path(f"/proc/{pid}/cwd").resolve() not in (root, root / "sites"):
            raise RuntimeError("Process ownership mismatch")
        os.killpg(pid, signal.SIGTERM)
        p.unlink()
        if name == "worker":
            time.sleep(1)
            connect(root, meta["sites"][0], "service@p1.example.invalid")
            persisted = frappe.enqueue(worker_probe, tag="queued-before-redis-restart")
    time.sleep(2)
    start(root)
    time.sleep(2)
    persisted_state = wait(persisted)
    check(results, "P1-T3-queued-recovery", bool(persisted_state)
          and persisted_state["site"] == meta["sites"][0],
          "Queued job persisted through owned Redis restart", persisted_state)
    connect(root, meta["sites"][0], "service@p1.example.invalid")
    restored = frappe.enqueue(worker_probe, tag="after-redis-worker-restart")
    after = wait(restored)
    check(results, "P1-T3-redis-worker-restart", bool(after) and after["site"] == meta["sites"][0]
          and after["pid"] != state["pid"], "Owned Redis and worker restart, A has correct context", after)
    check_worker_idle(root, meta, results)
    frappe.destroy()
    write(evidence / "result.json", {"run_id": evidence.name, "started_at": started,
          "finished_at": datetime.now(timezone.utc).isoformat(), "task_ids": ["P1"], "layer": "migration/native/queue",
          "code_ref": {"base_sha": meta["base_sha"], "dirty": True}, "environment": {"sites": meta["sites"], "root": str(root)},
          "commands": [{"command": "operations.py --run-id " + run_id, "exit_code": 0}],
          "results": results, "limitations": ["Legacy baseline uses current HEAD schema; older historical schema versions require a separate supported profile."],
          "overall_status": "PASS" if all(r["status"] == "PASS" for r in results) else "FAIL"})

    if any(item["status"] == "FAIL" for item in results):
        raise SystemExit(1)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--evidence", type=Path, required=True)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--scheduler-only", action="store_true")
    mode.add_argument("--worker-idle-only", action="store_true")
    args = parser.parse_args()
    main(args.run_id, args.evidence.resolve(), args.scheduler_only, args.worker_idle_only)
