"""Explicit CLI provisioning for scoped, forward-only PM and reporting automation."""
from datetime import timedelta

import frappe
from frappe.utils import getdate

from smart_helpdesk.api import execute
from smart_helpdesk.tasks import automation_status, build_daily_reports, generate_due_pm


def runtime_status():
    """Read-only CLI status, separated from configuration and future job acceptance."""
    if frappe.session.user != "Administrator":
        frappe.throw("Administrator required", frappe.PermissionError)
    from frappe.utils.scheduler import is_scheduler_disabled, is_scheduler_inactive
    return {"configuration":automation_status(), "scheduler_disabled":is_scheduler_disabled(verbose=False),
        "scheduler_inactive":is_scheduler_inactive(verbose=False),
        "jobs":frappe.get_all("Scheduled Job Type", filters={"method":["in",[
            "smart_helpdesk.tasks.generate_due_pm","smart_helpdesk.tasks.build_daily_reports"]]},
            fields=["method","stopped","last_execution"])}


def configure(dry_run=True, starts_on=None):
    """Not an HTTP endpoint. Never modify existing users, grants or business records."""
    if frappe.session.user != "Administrator":
        frappe.throw("Administrator provisioning required", frappe.PermissionError)
    from frappe.utils import cint
    dry_run = bool(cint(dry_run))
    start = getdate(starts_on) if starts_on else getdate() + timedelta(days=1)
    if start <= getdate():
        frappe.throw("Automation activation must start on a future date to preserve existing data")
    sites = frappe.get_all("SHD Site", filters={"status": "Active"}, fields=["name", "company", "customer"])
    if not sites:
        frappe.throw("An active site is required")
    identities = [("shd_scheduler_user", "shd.pm.automation@example.invalid", "AIS Dispatcher", ["Service"]),
                  ("shd_report_user", "shd.kpi.automation@example.invalid", "AIS Billing Accountant", ["Service", "Finance"])]
    for setting, user, role, resources in identities:
        if frappe.conf.get(setting) and frappe.conf.get(setting) != user:
            frappe.throw("Existing automation identity requires a separate compatibility review")
        if frappe.db.exists("User", user):
            if not frappe.db.get_value("User", user, "enabled") or set(frappe.get_roles(user)) - {role, "All", "Guest", "Desk User"}:
                frappe.throw("Existing automation account has an unexpected role profile")
            existing = frappe.get_all("SHD Access Grant", filters={"user": user, "status": "Active"}, fields=["*"])
            for grant in existing:
                if grant.resource_type not in resources or grant.actions != "read,operate" or not any(
                    (grant.company, grant.customer, grant.site) == (s.company, s.customer, s.name) for s in sites):
                    frappe.throw("Existing automation grants require a separate compatibility review")
    if dry_run:
        return {"dry_run": True, "starts_on": str(start), "scopes": len(sites), "pm_horizon_days": 7,
                "existing_records_changed": False}
    for setting, user, role, resources in identities:
        if not frappe.db.exists("User", user):
            frappe.get_doc({"doctype": "User", "email": user, "first_name": "Tự động bảo trì" if role == "AIS Dispatcher" else "Tự động báo cáo",
                "send_welcome_email": 0, "roles": [{"role": role}], "new_password": frappe.generate_hash(length=48)}).insert(ignore_permissions=True)
        for site in sites:
            for resource in resources:
                scope = {"company": site.company, "customer": site.customer, "site": site.name,
                         "user": user, "resource_type": resource, "actions": "read,operate"}
                if not frappe.db.exists("SHD Access Grant", {**scope, "status": "Active"}):
                    execute("register", {"record_type": "SHD Access Grant", "values": scope},
                            "oi-automation-grant:" + frappe.generate_hash(length=24))
    frappe.db.commit()
    # Write cutovers before identities: an already-running scheduler cannot observe an enabled, unbounded job.
    settings = {"shd_pm_start_date": str(start), "shd_report_start_date": str(start),
                "shd_pm_horizon_days": 7, "shd_report_lookback_days": 1,
                "shd_scheduler_user": identities[0][1], "shd_report_user": identities[1][1]}
    from frappe.installer import update_site_config
    for key, value in settings.items():
        update_site_config(key, value)
        frappe.conf[key] = value
    return {"dry_run": False, "configuration": automation_status(), "scopes": len(sites),
            "pm_preview": generate_due_pm(dry_run=True), "report_preview": build_daily_reports(dry_run=True)}
