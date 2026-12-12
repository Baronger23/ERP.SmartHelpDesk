import frappe


def get_context(context):
    context.no_cache = 1
    context.title = "Cổng khách hàng · Smart HelpDesk"
    context.has_portal = frappe.session.user != "Guest" and "AIS Customer Portal" in frappe.get_roles()
