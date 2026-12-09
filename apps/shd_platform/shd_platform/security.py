"""Control Plane authorization, immutable records and trusted ingress."""
import hmac
import json
from contextlib import contextmanager

import frappe
from shd_platform.schema import MODELS


def is_admin(user=None):
    user = user or frappe.session.user
    return user == "Administrator" or "SHD Platform Admin" in frappe.get_roles(user)


@contextmanager
def command_mode():
    previous = frappe.flags.shd_platform_command
    frappe.flags.shd_platform_command = True
    try:
        yield
    finally:
        frappe.flags.shd_platform_command = previous


def guard_write(doc, method=None):
    if doc.doctype in MODELS and not (frappe.flags.shd_platform_command or frappe.flags.in_install or frappe.flags.in_migrate):
        frappe.throw("Use the authorized platform commands", frappe.PermissionError)


def guard_delete(doc, method=None):
    if doc.doctype in MODELS:
        frappe.throw("Platform records cannot be deleted; use lifecycle operations", frappe.PermissionError)


def conditions(doctype, user=None):
    user = user or frappe.session.user
    if user == "Guest" or not frappe.db.get_value("User", user, "enabled"):
        return "1=0"
    if is_admin(user):
        return ""
    if "SHD Tenant Owner" not in frappe.get_roles(user):
        return "1=0"
    table = "`tab" + doctype + "`"
    escaped = frappe.db.escape(user)
    if doctype == "Platform Request Receipt":
        return table + ".principal=" + escaped
    if doctype in {"Platform Registry Publication", "Platform Pool"}:
        return "1=0"
    column = "name" if doctype == "Platform Tenant" else "tenant"
    return (table + ".`" + column + "` IN (SELECT tenant FROM `tabPlatform Membership` WHERE principal="
            + escaped + " AND status='Active' AND membership_role='Owner')")


def has_permission(doc, user=None, permission_type=None, **kwargs):
    permission_type = permission_type or kwargs.get("ptype")
    if permission_type not in (None, "read", "select"):
        return False
    user = user or frappe.session.user
    condition = conditions(doc.doctype, user)
    if not condition:
        return True
    if condition == "1=0":
        return False
    return bool(frappe.db.sql("SELECT name FROM `tab" + doc.doctype + "` WHERE name=%s AND " + condition, doc.name))


for _name in MODELS:
    def _query(user=None, _doctype=_name):
        return conditions(_doctype, user)
    globals()["query_" + _name.lower().replace(" ", "_")] = _query


def before_request():
    from frappe.config import get_site_config
    config = get_site_config(cached=False)
    expected = config.get("shd_trusted_ingress_secret")
    if not expected or not hmac.compare_digest(str(expected), frappe.get_request_header("X-SHD-Ingress-Token") or ""):
        frappe.throw("Trusted platform ingress required", frappe.PermissionError)


def after_request(response):
    if not frappe.local.request.path.startswith(("/api/", "/console")):
        return
    response.headers["Cache-Control"] = "no-store"
    response.headers["X-Content-Type-Options"] = "nosniff"
    if frappe.local.request.path.startswith("/api/method/shd_platform.") and response.status_code >= 400:
        try:
            data = response.get_json()
        except (ValueError, TypeError):
            data = None
        if not isinstance(data, dict) or not isinstance(data.get("message"), dict) or "error" not in data["message"]:
            code = {400: "INVALID_REQUEST", 401: "AUTH_REQUIRED", 403: "FORBIDDEN", 404: "NOT_FOUND", 429: "RATE_LIMITED"}.get(response.status_code, "DEPENDENCY_UNAVAILABLE")
            response.set_data(json.dumps({"message": {"api_version": 1, "error": {"code": code, "retryable": response.status_code >= 500}}}))
            response.headers["Content-Type"] = "application/json"
