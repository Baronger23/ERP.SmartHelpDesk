"""Unprivileged provision reconciler; durable intent lives in the Control DB."""
import argparse
import json
import os
import time
from pathlib import Path

import frappe
from localio import owned

parser = argparse.ArgumentParser()
parser.add_argument("--runtime", required=True)
args = parser.parse_args()
root, marker = owned(args.runtime)
os.chdir(root / "control/sites")
os.environ["FRAPPE_BENCH_ROOT"] = str(root / "control")
while True:
    try:
        frappe.init(marker["control_site"], sites_path=".")
        frappe.connect()
        frappe.set_user(frappe.conf.get("shd_platform_worker_user") or "worker@p2.example.invalid")
        from shd_platform.jobs import run_one
        worked = run_one()
    except Exception:
        # Detailed exceptions may include connection strings. Keep the public
        # worker output bounded; per-operation errors are sanitized in the DB.
        print("PROVISIONING_DEPENDENCY_UNAVAILABLE", flush=True)
        worked = False
    finally:
        frappe.destroy()
    if not worked: time.sleep(2)
