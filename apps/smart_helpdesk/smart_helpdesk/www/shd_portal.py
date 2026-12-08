import frappe
from smart_helpdesk import __version__


def get_context(context):
    context.no_cache = 1
    context.asset_version = __version__
    if frappe.session.user == "Guest":
        frappe.local.flags.redirect_location = "/login?redirect-to=/shd_portal"
        raise frappe.Redirect
    if "AIS Customer Portal" not in frappe.get_roles():
        frappe.throw("Customer role required", frappe.PermissionError)
    context.title = "Dịch vụ bảo trì"
