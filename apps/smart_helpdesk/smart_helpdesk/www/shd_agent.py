import frappe
from smart_helpdesk.agent_policy import staff_intents_for


def get_context(context):
    context.no_cache=1
    if frappe.session.user=="Guest":
        frappe.local.flags.redirect_location="/login?redirect-to=/shd_agent"
        raise frappe.Redirect
    context.title="Trợ lý nghiệp vụ"
    context.named_staff=bool(staff_intents_for(frappe.session.user, set(frappe.get_roles())))
