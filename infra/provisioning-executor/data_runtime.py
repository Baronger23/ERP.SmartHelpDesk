"""Native RQ and scheduling, admitted only by the published pool projection."""
import argparse
import json
import os
import secrets
import time
from datetime import datetime, timezone

import frappe
from localio import atomic_json, owned

parser = argparse.ArgumentParser()
parser.add_argument("task", choices=("data-worker", "data-scheduler"))
parser.add_argument("--runtime", required=True)
args = parser.parse_args()
root, marker = owned(args.runtime)
if args.task == "data-worker":
    from frappe.utils.background_jobs import get_queue
    from rq import SimpleWorker
    frappe.init(site="", sites_path=".")
    queues = [get_queue(name) for name in ("short", "default", "long")]
    name = f"shd-p2-{marker['run_id']}-{os.getpid()}-{secrets.token_hex(4)}"
    atomic_json(root / "data/run/worker-state.json", {"name": name, "pid": os.getpid()})
    SimpleWorker(queues, connection=queues[0].connection, name=name, worker_ttl=60).work(with_scheduler=False)
else:
    from filelock import FileLock
    from frappe.utils.scheduler import enqueue_events_for_site
    from smart_helpdesk.tenant_boundary import require_platform_license
    scheduler_lock = FileLock(str(root / "data/config/scheduler_process"))
    scheduler_lock.acquire(blocking=False)  # Match native health/one-scheduler semantics.
    while True:
        projection = json.loads((root / "data/config/platform-registry.json").read_text())
        states = []
        for entry in projection["tenants"]:
            site = entry["site_key"]
            if not site.endswith("." + marker["domain_suffix"]) or "/" in site:
                raise RuntimeError("OWNERSHIP_MISMATCH")
            policy = json.loads((root / "data/sites" / site / "site_config.json").read_text())
            admitted = entry["enabled"] and not policy.get("shd_tenant_paused") and not policy.get("pause_scheduler")
            if admitted:
                try: require_platform_license(policy)
                except frappe.PermissionError: admitted = False
            if admitted: enqueue_events_for_site(site)
            states.append({"site": site, "admitted": bool(admitted)})
        atomic_json(root / "data/run/scheduler-state.json", {"at": datetime.now(timezone.utc).isoformat(),
            "registry_generation": projection["generation"], "sites": states})
        time.sleep(15)
