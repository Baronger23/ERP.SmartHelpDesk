import frappe
from smart_helpdesk.schema import ROLES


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
