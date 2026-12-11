import frappe
from smart_helpdesk.agent_policy import intents_for


def home(user):
    if user=="Administrator":
        return "desk/smart-helpdesk"
    roles=set(frappe.get_roles(user))
    if "AIS Field Technician" in roles and "AIS Service Manager" not in roles:
        return "tech" if frappe.conf.get("shd_react_technician") else "shd_work"
    if frappe.conf.get("shd_react_operations") and roles & {
        "AIS Service Manager", "AIS Dispatcher", "AIS Warehouse Keeper",
        "AIS Purchasing", "AIS Billing Accountant", "AIS Knowledge Reviewer"
    }:
        return "ops"
    if intents_for(roles):
        return "shd_agent"
    if "AIS Customer Portal" in roles:
        return "portal" if frappe.conf.get("shd_react_portal") else "shd_portal"
    if "AIS Knowledge Reviewer" in roles:
        return "shd_knowledge"
