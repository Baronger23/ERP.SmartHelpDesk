import frappe


def get_context(context):
    context.no_cache=1
    if frappe.session.user=="Guest":
        frappe.local.flags.redirect_location="/login?redirect-to=/shd_knowledge"
        raise frappe.Redirect
    context.title="Tri thức đã kiểm duyệt"
    context.can_index=frappe.session.user=="Administrator" or bool(set(frappe.get_roles()) & {"AIS Service Manager","AIS Knowledge Reviewer"})
