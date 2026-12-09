"""Periodic native scheduling restricted to this pool's static tenant registry."""
import json
import time
from datetime import datetime, timezone
from pathlib import Path

from pool import owned, write
from frappe.utils.scheduler import enqueue_events_for_site

root = Path.cwd().parent
meta = json.loads((root / "owner.json").read_text())
root = owned(meta["run_id"])
while True:
    registry = json.loads((root / "registry.json").read_text())
    if {tenant["site"] for tenant in registry["tenants"]} != set(meta["sites"]):
        raise RuntimeError("Scheduler registry ownership mismatch")
    states = []
    for tenant in registry["tenants"]:
        policy = json.loads((root / "sites" / tenant["site"] / "site_config.json").read_text())
        paused = policy.get("shd_tenant_paused") or policy.get("pause_scheduler")
        if not paused:
            enqueue_events_for_site(tenant["site"])
        states.append({"site": tenant["site"], "paused": bool(paused)})
    write(root / "scheduler-state.json", {"observed_at": datetime.now(timezone.utc).isoformat(), "sites": states})
    time.sleep(30)
