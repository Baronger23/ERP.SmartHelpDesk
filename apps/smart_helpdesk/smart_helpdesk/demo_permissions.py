"""Narrow existing synthetic technician accounts without resetting demo data."""
import re

import frappe

from smart_helpdesk.api import execute
from smart_helpdesk.schema import ROLES


def restrict_technicians():
    if not frappe.local.site.startswith("shd-test.") or frappe.session.user != "Administrator":
        frappe.throw("Administrator on a synthetic test site required", frappe.PermissionError)
    changes = []
    for name in frappe.get_all("User", filters={"enabled": 1}, pluck="name"):
        if not re.fullmatch(r"demo\.(?:tech|ops\.tech\.\d{2})@example\.invalid", name):
            continue
        roles = set(frappe.get_roles(name))
        if roles.intersection(ROLES) != {"AIS Field Technician"}:
            continue
        removed = "Stock User" in roles
        if removed:
            user = frappe.get_doc("User", name)
            user.set("roles", [row for row in user.roles if row.role != "Stock User"])
            user.save(ignore_permissions=True)
            frappe.clear_cache(user=name)
        replaced = []
        for grant in frappe.get_all("SHD Access Grant", filters={"user": name, "resource_type": "All", "status": "Active"},
                                    fields=["name", "company", "customer", "site", "warehouse", "actions", "valid_until"]):
            created = []
            for resource in ("Service", "Inventory", "Knowledge"):
                values = {key: grant.get(key) for key in ("company", "customer", "site", "warehouse", "actions", "valid_until")}
                values.update(user=name, resource_type=resource)
                result = execute("register", {"record_type": "SHD Access Grant", "values": values},
                                 "tech-least-privilege-" + grant.name + "-" + resource)
                created.append(result["name"])
            execute("revoke", {"record_type": "SHD Access Grant", "name": grant.name,
                    "reason": "Technician demo uses Service/Inventory/Knowledge; no broad Finance/Administration grant"},
                    "tech-least-privilege-revoke-" + grant.name)
            replaced.append({"old": grant.name, "new": created})
        if removed or replaced:
            changes.append({"user": name, "removed_stock_user": removed, "replaced_grants": replaced})
    return {"changed_users": changes, "count": len(changes)}


def restrict_finance_roles():
    """Keep Stock User for keepers and Purchase User for purchasers."""
    if not frappe.local.site.startswith("shd-test.") or frappe.session.user != "Administrator":
        frappe.throw("Administrator on a synthetic test site required", frappe.PermissionError)
    changed = []
    for name in frappe.get_all("User", filters={"enabled": 1}, pluck="name"):
        if not re.fullmatch(r"demo\.(?:ops\.)?(?:keeper|purchase)@example\.invalid", name):
            continue
        roles = set(frappe.get_roles(name))
        if roles.intersection(ROLES) not in ({"AIS Warehouse Keeper"}, {"AIS Purchasing"}):
            continue
        unwanted = {"Accounts User", "Purchase User"} if "AIS Warehouse Keeper" in roles else {"Accounts User", "Stock User"}
        if not roles.intersection(unwanted):
            continue
        user = frappe.get_doc("User", name)
        user.set("roles", [row for row in user.roles if row.role not in unwanted])
        user.save(ignore_permissions=True)
        frappe.clear_cache(user=name)
        changed.append(name)
    return {"changed_users": changed, "count": len(changed)}
