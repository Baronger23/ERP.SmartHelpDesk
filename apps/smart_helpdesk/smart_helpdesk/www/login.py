import frappe
from frappe.www.login import get_context as native_context
from smart_helpdesk.workspaces import landing, redirect


def get_context(context):
    context.no_cache = 1
    if frappe.session.user != "Guest":
        redirect("/" + landing())
    native_context(context)
    context.title = "Đăng nhập · Smart HelpDesk"
    context.app_name = "Smart HelpDesk"
