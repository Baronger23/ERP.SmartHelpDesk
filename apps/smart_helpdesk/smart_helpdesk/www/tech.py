import frappe
from smart_helpdesk.agent_policy import staff_intents_for
from smart_helpdesk.workspaces import context as workspace_context


def get_context(context):
    workspace_context(context, "tech")
    view = frappe.form_dict.get("view", "work")
    context.view = view if view in {"work", "assistant", "knowledge", "source"} else "work"
    roles = set(frappe.get_roles())
    context.title = "Không gian kỹ thuật"
    context.named_staff = bool(staff_intents_for(frappe.session.user, roles))
    context.named_technician = "AIS Field Technician" in roles and "AIS Service Manager" not in roles
    context.can_index = frappe.session.user == "Administrator" or "AIS Service Manager" in roles
    context.manager_work = not context.named_technician
    context.source_doctype = frappe.form_dict.get("doctype", "")
    context.source_name = frappe.form_dict.get("name", "")
    if context.manager_work and context.view == "work":
        from smart_helpdesk.workspace_api import modules
        context.workspace_modules = modules()
