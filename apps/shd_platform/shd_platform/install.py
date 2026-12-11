"""Idempotent platform-only metadata installation; never touches a tenant DB."""
import frappe
from shd_platform.schema import ROLES, UNIQUE


def before_install():
    for role in ROLES:
        if not frappe.db.exists("Role", role):
            frappe.get_doc({"doctype": "Role", "role_name": role, "desk_access": int(role == ROLES[0])}).insert(ignore_permissions=True)


def sync():
    before_install()
    from shd_platform.applicants import sync as sync_applicants
    sync_applicants()
    for name, fields in UNIQUE.items():
        frappe.db.add_unique(name, fields)
    frappe.db.add_index("Platform Provisioning Job", ["status", "next_retry_at", "lease_until"])
    frappe.db.add_index("Platform Audit Log", ["tenant", "recorded_at", "name"])
    pool = frappe.conf.get("shd_platform_pool")
    if pool and not frappe.db.exists("Platform Pool", pool):
        from shd_platform.security import command_mode
        with command_mode():
            frappe.get_doc({"doctype": "Platform Pool", "region": "local", "capacity": 20,
                "status": "Enabled"}).insert(ignore_permissions=True, set_name=pool)
