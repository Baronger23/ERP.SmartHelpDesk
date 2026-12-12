import frappe
from smart_helpdesk.agent_policy import staff_intents_for
from smart_helpdesk.workspaces import landing


def home(user):
    return landing(user)


def extend_bootinfo(bootinfo):
    user = frappe.session.user
    if staff_intents_for(user, set(frappe.get_roles(user))):
        bootinfo.shd_agent_chat = frappe.render_template("templates/includes/shd_chat.html", {})
