import frappe
from smart_helpdesk.agent_policy import staff_intents_for


def get_context(context):
    context.no_cache=1
    if frappe.session.user=="Guest":
        frappe.local.flags.redirect_location="/login?redirect-to=/shd_work"
        raise frappe.Redirect
    context.title="Công việc của tôi"
    user_roles=set(frappe.get_roles())
    context.named_technician=frappe.session.user!="Administrator" and "AIS Field Technician" in user_roles
    context.named_staff=bool(staff_intents_for(frappe.session.user, user_roles))
