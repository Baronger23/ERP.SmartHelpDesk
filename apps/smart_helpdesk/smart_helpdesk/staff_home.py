import frappe
from smart_helpdesk.schema import ROLES
from smart_helpdesk.agent_policy import staff_intents_for


def home(user):
    if user == "Guest":
        return "customer"
    if user == "Administrator":
        return "desk/smart-helpdesk"
    roles = set(frappe.get_roles(user))
    if roles.intersection(set(ROLES) - {"AIS Customer Portal"}):
        return "desk/smart-helpdesk"
    if "AIS Customer Portal" in roles:
        return "shd_portal"


def extend_bootinfo(bootinfo):
    user = frappe.session.user
    if staff_intents_for(user, set(frappe.get_roles(user))):
        bootinfo.shd_agent_chat = frappe.render_template("templates/includes/shd_chat.html", {})
