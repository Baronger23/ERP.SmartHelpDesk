"""One RQ worker process exercises alternating site contexts without forking."""
import frappe
from frappe.utils.background_jobs import get_queue
from rq import SimpleWorker

frappe.init(site="", sites_path=".")
queues = [get_queue(q) for q in ("short", "default", "long")]
# The local smoke run observed an idle Redis timeout with RQ's long default
# dequeue. Use short cycles and renew the heartbeat every 45 seconds.
SimpleWorker(queues, connection=queues[0].connection, name="shd-p1-owned-worker",
             worker_ttl=60).work(with_scheduler=False)
