import frappe


def get_context(context):
    context.no_cache=1
    if frappe.session.user=="Guest":
        frappe.local.flags.redirect_location="/login?redirect-to=/shd_work"
        raise frappe.Redirect
    context.title="Công việc của tôi"
    context.named_technician=frappe.session.user!="Administrator" and "AIS Field Technician" in frappe.get_roles()
