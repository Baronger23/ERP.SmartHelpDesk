"""Synthetic-only native RQ probe; no whitelisted endpoint or ERP mutation."""
import re
import time
import frappe


def run(key, hold=0):
    if not frappe.conf.get("shd_platform_synthetic") or not frappe.local.site.endswith(".localhost"):
        raise RuntimeError("SYNTHETIC_PROFILE_REQUIRED")
    if not re.fullmatch(r"p2-probe-[a-f0-9]{16}", key) or not 0 <= hold <= 8:
        raise ValueError("INVALID_PROBE")
    frappe.cache.set_value(key + ":stage", "started", expires_in_sec=600)
    time.sleep(hold)
    frappe.cache.set_value(key + ":stage", "finished", expires_in_sec=600)
    return {"site": frappe.local.site, "key": key}
