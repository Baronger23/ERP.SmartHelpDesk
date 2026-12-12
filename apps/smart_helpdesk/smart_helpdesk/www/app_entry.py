import frappe
from smart_helpdesk.workspaces import landing, redirect


def get_context(context):
    context.no_cache = 1
    target = landing()
    if target != "app-entry":
        redirect("/" + target)
    context.title = "Chưa có quyền truy cập"
