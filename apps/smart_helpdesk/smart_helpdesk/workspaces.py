"""Application entry points. Roles select a workspace; grants still control data."""
from urllib.parse import urlencode

import frappe

from smart_helpdesk.schema import ROLES

STAFF_ROLES = set(ROLES) - {"AIS Customer Portal"}
TECH_ROLES = {"AIS Field Technician", "AIS Service Manager"}
OPS_ROLES = (STAFF_ROLES - {"AIS Field Technician"}) | {"System Manager"}


def access(user=None):
    user = user or frappe.session.user
    roles = set(frappe.get_roles(user)) if user != "Guest" else set()
    staff = user == "Administrator" or bool(roles & (STAFF_ROLES | {"System Manager"}))
    enabled = user == "Guest" or bool(frappe.db.get_value("User", user, "enabled"))
    return {
        "customer": enabled and "AIS Customer Portal" in roles and not staff,
        "tech": enabled and (user == "Administrator" or bool(roles & TECH_ROLES)),
        "ops": enabled and (user == "Administrator" or bool(roles & OPS_ROLES)),
    }


def landing(user=None):
    user = user or frappe.session.user
    if user == "Guest":
        return "login"
    allowed = access(user)
    if allowed["tech"] and user != "Administrator":
        return "tech"
    if allowed["ops"]:
        return "ops"
    if allowed["customer"]:
        return "customer"
    return "app-entry"


def redirect(path):
    frappe.local.flags.redirect_location = path
    raise frappe.Redirect


def require(area, login=False):
    if frappe.session.user == "Guest":
        if login:
            redirect("/login?" + urlencode({"redirect-to": "/app-entry"}))
        frappe.throw("Vui lòng đăng nhập.", frappe.PermissionError)
    if not access().get(area):
        frappe.throw("Tài khoản chưa được cấp quyền vào khu vực này.", frappe.PermissionError)


def context(context, area):
    context.no_cache = 1
    require(area, login=True)
    context.workspace_access = access()
    context.named_staff = area in {"tech", "ops"}
    context.full_name = frappe.db.get_value("User", frappe.session.user, "full_name")
