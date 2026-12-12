import frappe
from smart_helpdesk.agent_policy import staff_intents_for
from smart_helpdesk.workspace_api import modules
from smart_helpdesk.workspaces import context as workspace_context


def get_context(context):
    workspace_context(context, "ops")
    context.title = "Không gian vận hành"
    context.workspace_modules = modules()
    roles = set(frappe.get_roles())
    context.named_staff = bool(staff_intents_for(frappe.session.user, roles))
    context.view = frappe.form_dict.get("view", "modules")
    context.can_index = frappe.session.user == "Administrator" or bool(roles & {"AIS Service Manager", "AIS Knowledge Reviewer"})
    context.module_id = frappe.form_dict.get("module", "")
    if context.module_id and context.module_id not in {row["id"] for row in context.workspace_modules}:
        frappe.throw("Module ngoài quyền truy cập.", frappe.PermissionError)
