import frappe
from smart_helpdesk.agent_policy import staff_intents_for


def get_context(context):
    context.no_cache=1
    if frappe.session.user=="Guest":
        frappe.local.flags.redirect_location="/login?redirect-to=/shd_knowledge"
        raise frappe.Redirect
    context.title="Tri thức đã kiểm duyệt"
    user_roles=set(frappe.get_roles())
    context.can_index=frappe.session.user=="Administrator" or bool(user_roles & {"AIS Service Manager","AIS Knowledge Reviewer"})
    context.named_staff=bool(staff_intents_for(frappe.session.user, user_roles))
