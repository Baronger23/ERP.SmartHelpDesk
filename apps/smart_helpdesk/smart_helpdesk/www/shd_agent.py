import frappe
from smart_helpdesk.agent_policy import intents_for


def get_context(context):
    context.no_cache=1
    if frappe.session.user=="Guest":
        frappe.local.flags.redirect_location="/login?redirect-to=/shd_agent"
        raise frappe.Redirect
    context.title="Trợ lý nghiệp vụ"
    context.named_staff=frappe.session.user!="Administrator" and bool(intents_for(set(frappe.get_roles())))
