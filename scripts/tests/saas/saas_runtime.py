"""Synthetic fixtures and worker probes, loaded only by the owned P1 Bench."""
import hashlib
import json
import os
from datetime import timedelta
from pathlib import Path
from unittest.mock import patch

import frappe
from frappe.utils import now_datetime

from smart_helpdesk.api import execute


def require_owned():
    if not (frappe.local.site.startswith("shd-test.p1-") and frappe.conf.get("shd_p1_run")):
        raise RuntimeError("Owned synthetic P1 site required")


def seed(label, password, tls_port=8443):
    require_owned()
    from smart_helpdesk.tests.fixtures import seed as baseline_seed
    baseline_seed()
    company = f"{label} Synthetic"
    if not frappe.db.exists("Company", company):
        frappe.get_doc({"doctype": "Company", "company_name": company, "abbr": label,
                        "country": "Vietnam", "default_currency": "VND"}).insert()
    frappe.get_doc({"doctype": "Customer", "customer_name": "SHD Shared Customer",
                    "customer_type": "Company", "customer_group": "Commercial",
                    "territory": "All Territories"}).insert()
    users = {
        "manager": ["AIS Service Manager", "System Manager", "Stock Manager", "Purchase Manager", "Accounts Manager"],
        "customer": ["AIS Customer Portal"],
        "dispatch": ["AIS Dispatcher"],
        "tech": ["AIS Field Technician"],
        "accounting": ["AIS Billing Accountant"],
        "service": ["AIS Dispatcher"],
        "switched": ["AIS Dispatcher"] if label == "AIS" else ["AIS Customer Portal"],
    }
    from frappe.utils.password import update_password
    for key, roles in users.items():
        email = f"{key}@p1.example.invalid"
        frappe.get_doc({"doctype": "User", "email": email, "first_name": f"{label} {key}",
                        "user_type": "Website User" if key == "customer" else "System User",
                        "send_welcome_email": 0, "roles": [{"role": r} for r in roles]}).insert()
        update_password(email, password)
    now = now_datetime()
    original = frappe.model.document.set_new_name
    names = {"SHD Site": "P1-SHARED-SITE", "SHD Equipment": "P1-SHARED-EQUIPMENT",
             "SHD Agreement": "P1-SHARED-AGREEMENT", "SHD Request": "P1-SHARED-REQUEST"}

    def fixed_name(doc):
        if doc.doctype in names:
            doc.name = names[doc.doctype]
        else:
            original(doc)

    def register(kind, values, key):
        return execute("register", {"record_type": kind, "values": values}, "p1-fixture-" + key)

    with patch("frappe.model.document.set_new_name", fixed_name):
        base = {"company": company, "customer": "SHD Shared Customer"}
        register("SHD Site", {**base, "title": label + " Industrial Plant"}, "site")
        base["site"] = names["SHD Site"]
        register("SHD Equipment", {**base, "equipment_code": "P1-SHARED-EQ",
                 "model": "P1-COMPRESSOR", "serial_number": label + "-ONLY"}, "equipment")
        register("SHD Agreement", {**base, "title": label + " Agreement",
                 "equipment": names["SHD Equipment"], "valid_from": now - timedelta(days=30),
                 "valid_until": now + timedelta(days=365), "service_type": "Repair",
                 "policy": {"anchor": "received_at", "timezone": "Asia/Ho_Chi_Minh",
                 "calendar": "24x7", "response_minutes": 30, "restoration_minutes": 120,
                 "pause_policy": "No pause", "callback_window_hours": 24}}, "agreement")
        execute("activate", {"record_type": "SHD Agreement", "name": names["SHD Agreement"]}, "p1-activate-shared")
        for key in users:
            register("SHD Access Grant", {**base, "user": f"{key}@p1.example.invalid",
                     "resource_type": "All" if key != "customer" else "Service",
                     "actions": "read,operate"}, "grant-" + key)
        for authority in ("Accept", "Approve Cost"):
            register("SHD Contact Authority", {**base, "user": "customer@p1.example.invalid",
                     "authority": authority, "amount_limit": 1000000,
                     "valid_from": now - timedelta(days=30), "valid_until": now + timedelta(days=365)}, authority)
        payload = {**base, "subject": label + " ONLY compressor inspection",
                   "equipment": names["SHD Equipment"], "reported_at": str(now), "received_at": str(now)}
        frappe.set_user("customer@p1.example.invalid")
        request = execute("receive_request", payload, "p1-shared-command-key")
    frappe.set_user("Administrator")
    from frappe.utils.file_manager import save_file
    body = (label + " PRIVATE EVIDENCE\n").encode()
    attachment = save_file("p1-shared.txt", body, "SHD Request", request["name"], is_private=1)
    # Cross-tenant-only names test guessed identifiers as well as same-name reads.
    unique_request = execute("receive_request", {**payload, "subject": label + " unique sentinel"}, "p1-unique-request")
    frappe.db.set_default("company", company)
    frappe.db.set_value("User", "Administrator", "first_name", label + " Admin")
    from frappe.desk.page.setup_wizard.setup_wizard import disable_future_access, enable_setup_wizard_complete
    for app in frappe.get_installed_apps():
        enable_setup_wizard_complete(app)
    disable_future_access()
    frappe.db.set_single_value("System Settings", "setup_complete", 1)
    frappe.clear_cache()
    frappe.db.commit()
    config = Path(frappe.get_site_path("site_config.json"))
    data = json.loads(config.read_text())
    data.update(shd_scheduler_user="service@p1.example.invalid", shd_report_user="service@p1.example.invalid",
                shd_notification_user="service@p1.example.invalid", shd_report_lookback_days=1,
                host_name=f"https://{frappe.local.site}:{tls_port}")
    config.write_text(json.dumps(data, indent=2))
    return {"label": label, "company": company, "site": frappe.local.site, "scope": base,
            "request": request, "replay_payload": payload, "file_url": attachment.file_url,
            "unique_request": unique_request["name"],
            "file_sha256": hashlib.sha256(body).hexdigest(), "users": list(users),
            "db_identity": frappe.db.sql("select database(),current_user()")[0]}


def worker_probe(tag, fail=False):
    require_owned()
    state = {"site": frappe.local.site, "user": frappe.session.user,
             "db": frappe.db.sql("select database()")[0][0], "pid": os.getpid(), "tag": tag}
    frappe.cache.set_value("p1-shared-cache", state)
    frappe.cache.set_value("p1-probe:" + tag, state)
    frappe.publish_realtime("p1_probe", {"tag": tag, "site": frappe.local.site},
                            user="manager@p1.example.invalid")
    if fail:
        raise ValueError("P1_SYNTHETIC_FAILURE")
    return state
