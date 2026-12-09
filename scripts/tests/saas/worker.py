"""One RQ worker process exercises alternating site contexts without forking."""
import frappe
import os
import secrets
from pathlib import Path
from frappe.utils.background_jobs import get_queue
from rq import SimpleWorker
from pool import write

frappe.init(site="", sites_path=".")
queues = [get_queue(q) for q in ("short", "default", "long")]
# The local smoke run observed an idle Redis timeout with RQ's long default
# dequeue. Use short cycles and renew the heartbeat every 45 seconds.
root = Path.cwd().parent
name = f"shd-p1-{root.name}-{os.getpid()}-{secrets.token_hex(4)}"
write(root / "worker-state.json", {"name": name, "pid": os.getpid()})
SimpleWorker(queues, connection=queues[0].connection, name=name, worker_ttl=60).work(with_scheduler=False)
