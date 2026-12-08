import frappe
from smart_helpdesk.agent_policy import intents_for


def home(user):
    if user=="Administrator":
        return "desk/smart-helpdesk"
    roles=set(frappe.get_roles(user))
    if "AIS Field Technician" in roles and "AIS Service Manager" not in roles:
        return "shd_work"
    if intents_for(roles):
        return "shd_agent"
    if "AIS Customer Portal" in roles:
        return "shd_portal"
    if "AIS Knowledge Reviewer" in roles:
        return "shd_knowledge"
