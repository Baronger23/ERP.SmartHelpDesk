import frappe
from smart_helpdesk.workspaces import context as workspace_context


def get_context(context):
    workspace_context(context, "customer")
    context.title = "Dịch vụ bảo trì"
